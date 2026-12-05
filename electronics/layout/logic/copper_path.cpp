// Shortest paths through the six copper layers. Coordinates are grid indices.
#include <algorithm>
#include <cstdint>
#include <queue>
#include <vector>
#include <utility>
#include <limits>

extern "C" int find_path(int nx,int ny,const uint8_t *legal,const uint8_t *vias,
                         const uint8_t *targets,const int *sources,int count,int *path,int capacity) {
    const int area=nx*ny, nodes=area*6;
    std::vector<int> distance(nodes,std::numeric_limits<int>::max()),parent(nodes,-1);
    using Entry=std::pair<int,int>;
    std::priority_queue<Entry,std::vector<Entry>,std::greater<Entry>> queue;
    for(int i=0;i<count;i++) {
        int s=sources[i];
        if(legal[s] && distance[s]) {distance[s]=0;queue.emplace(0,s);}
    }
    const int dx[]={1,1,0,-1,-1,-1,0,1},dy[]={0,1,1,1,0,-1,-1,-1};
    while(!queue.empty()){
        auto [d,u]=queue.top();queue.pop();
        if(distance[u]!=d)continue;
        if(targets[u]){
            int i=0;
            for(int p=u;p>=0;p=parent[p]){
                if(i==capacity)return -1;
                path[i++]=p;
            }
            std::reverse(path,path+i);return i;
        }
        int slot=u%area,x=slot%nx,y=slot/nx,l=u/area;
        auto add=[&](int v,int cost){
            if(legal[v] && d+cost<distance[v]){
                distance[v]=d+cost;parent[v]=u;queue.emplace(d+cost,v);
            }
        };
        for(int i=0;i<8;i++){
            int xx=x+dx[i],yy=y+dy[i];
            if(xx<0||xx>=nx||yy<0||yy>=ny)continue;
            int v=u+dx[i]+nx*dy[i];
            if((i%2) && (!legal[u+dx[i]] || !legal[u+nx*dy[i]]))continue;
            add(v,(i%2?14:10)+std::max<int>(0,legal[v]-1));
        }
        if(vias[slot]) for(int k=0;k<6;k++)if(k!=l)add(k*area+slot,350);
    }
    return 0;
}
