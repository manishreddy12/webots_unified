cd /home/opp_env
export PERIMETER_SPOOL=/mnt/d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/.runtime/bridge
opp_env run flora-latest -c 'export PERIMETER_SPOOL=/mnt/d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/.runtime/bridge; cd /home/opp_env/flora-perimeter/simulations; opp_run_dbg -u Cmdenv -n ../src:.:/home/opp_env/inet-4.6.0/src -l ../src/flora -l /home/opp_env/inet-4.6.0/src/INET omnetpp.ini --sim-time-limit=3600s'
