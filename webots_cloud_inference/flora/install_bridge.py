"""Create an isolated FLoRA copy and apply the 1.3.2 bridge hooks. Run in WSL."""
from pathlib import Path
import shutil, sys
source, target, spool = map(Path, sys.argv[1:4])
if target.exists():
    raise SystemExit('Target already exists; choose a fresh directory')
shutil.copytree(source, target, ignore=shutil.ignore_patterns('out', 'results', '.git'))
spool.mkdir(parents=True, exist_ok=True)
for name in ('in1','in2','out'):
    (spool/name).mkdir(exist_ok=True)
header = r'''
#include <filesystem>
#include <fstream>
#include <cstdlib>
#include <algorithm>
#include <vector>
namespace perimeter {
inline std::filesystem::path root() {
    const char *p = std::getenv("PERIMETER_SPOOL");
    if (!p) throw omnetpp::cRuntimeError("PERIMETER_SPOOL is required");
    return p;
}
inline std::string take(int device) {
    auto dir = root() / ("in" + std::to_string(device));
    std::vector<std::filesystem::directory_entry> pending;
    for (auto &f : std::filesystem::directory_iterator(dir))
        if (f.path().extension() == ".pkt") pending.push_back(f);
    std::sort(pending.begin(), pending.end(), [](const auto &a, const auto &b) {
        bool ap = a.path().filename().string().rfind("priority-", 0) == 0;
        bool bp = b.path().filename().string().rfind("priority-", 0) == 0;
        if (ap != bp) return ap;
        return a.last_write_time() < b.last_write_time();
    });
    for (auto &f : pending) {
        std::ifstream input(f.path()); std::string hex; input >> hex;
        if (hex.size() != 72 || hex.find_first_not_of("0123456789abcdef") != std::string::npos)
            throw omnetpp::cRuntimeError("Invalid perimeter frame");
        std::filesystem::remove(f.path()); return hex;
    }
    return "";
}
inline void output(const std::string &hex) {
    if (hex.empty()) return;
    auto path = root() / "out" / (hex.substr(4,32) + ".pkt");
    auto temp = path; temp += ".tmp";
    { std::ofstream out(temp); out << hex; }
    std::filesystem::rename(temp,path);
}
}
'''
(target/'src/PerimeterBridge.h').write_text(header)
p=target/'src/LoRaApp/LoRaAppPacket.msg'
s=p.read_text(); pos=s.rfind('}')
s=s[:pos]+'    string perimeterHex;\n'+s[pos:]; p.write_text(s)
p=target/'src/LoRaApp/SimpleLoRaApp.cc'
s=p.read_text().replace('#include "SimpleLoRaApp.h"', '#include "SimpleLoRaApp.h"\n#include "PerimeterBridge.h"')
s=s.replace('            sendJoinRequest();','            sendJoinRequest();')
s=s.replace('    auto pktRequest = new Packet("DataFrame");','    auto hex = perimeter::take(getParentModule()->getIndex()+1);\n    if (hex.empty()) return;\n    EV_WARN << "[flora-edge-tx] protocol=simulated-LoRaApp packet=1 payload_bytes=" << hex.size()/2 << " payload_hex=" << hex << endl;\n    auto pktRequest = new Packet("DataFrame");')
s=s.replace('payload->setChunkLength(B(par("dataSize").intValue()));','payload->setChunkLength(B(hex.size()/2));\n    payload->setPerimeterHex(hex.c_str());')
p.write_text(s)
p=target/'src/LoRa/NetworkServerApp.cc'
s=p.read_text().replace('#include "NetworkServerApp.h"','#include "NetworkServerApp.h"\n#include "PerimeterBridge.h"')
needle='    emit(LoRa_ServerPacketReceived, true);'
s=s.replace(needle,'''    auto copy = pkt->dup();
    copy->removeAtFront<LoRaMacFrame>();
    auto app = copy->peekAtFront<LoRaAppPacket>();
    perimeter::output(app->getPerimeterHex());
    EV_WARN << "[flora-network-delivered] protocol=simulated-LoRaApp packet=1 payload_bytes=" << app->getPerimeterHex().size()/2 << " payload_hex=" << app->getPerimeterHex() << endl;
    delete copy;
'''+needle)
p.write_text(s)
p=target/'simulations/omnetpp.ini'
s=p.read_text().replace('**.numberOfNodes = 1','**.numberOfNodes = 2').replace('repeat = 30','repeat = 1').replace('exponential(1000s)','10s').replace('initialLoRaSF = 12','initialLoRaSF = 7')
s+='\nscheduler-class = "omnetpp::cRealTimeScheduler"\n**.loRaNodes[1].**.initialX = 310m\n**.loRaNodes[1].**.initialY = 350m\n**.loRaNodes[1].**.initFromDisplayString = false\n**.loRaNodes[1].**initialLoRaSF = 7\n'
s=s.replace('[General]', '[General]\n**.loRaNodes[0].app[0].timeToFirstPacket = 10s\n**.loRaNodes[1].app[0].timeToFirstPacket = 15s')
p.write_text(s)
print(target)
