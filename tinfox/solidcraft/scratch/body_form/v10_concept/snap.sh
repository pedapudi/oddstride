# snap.sh IN OUT VIEW  (views: studio side front top under rear)
case $3 in
 studio) cam='{"target":[60,0,10],"distance":1500,"yaw":-0.62,"pitch":0.42,"fov":0.43}';;
 side) cam='{"target":[60,0,-60],"distance":12000,"yaw":0,"pitch":0,"fov":0.062}';;
 front) cam='{"target":[100,0,-60],"distance":12000,"yaw":-1.5708,"pitch":0,"fov":0.055}';;
 top) cam='{"target":[40,0,0],"distance":12000,"yaw":0,"pitch":1.5707,"fov":0.062}';;
 under) cam='{"target":[60,0,0],"distance":1500,"yaw":-0.62,"pitch":-0.5,"fov":0.43}';;
 rear) cam='{"target":[0,0,0],"distance":1600,"yaw":2.52,"pitch":0.35,"fov":0.43}';;
 *) cam=$3;;
esac
SOLIDCRAFT_GPU=software /home/sunil/git/oddstride/tinfox/solidcraft/bin/sc snapshot --in $1 --out $2 --camera "$cam" --width ${W:-1440} --height ${H:-920} --no-grid --no-axes --quality ${Q:-normal} >/dev/null 2>&1
