// Six-layer A* search and geometric collision checking, dimensions in millimeters.
// Uses the owner's gridroute.py obstacle inflation and rip-up ordering principles.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <queue>
#include <vector>
#include <chrono>

struct Pt { double x,y; };
static double d2(Pt a,Pt b) { return (a.x-b.x)*(a.x-b.x)+(a.y-b.y)*(a.y-b.y); }
static double segmentDistance(Pt p,Pt a,Pt b) {
    double ll=d2(a,b); double t=ll ? std::clamp(((p.x-a.x)*(b.x-a.x)+(p.y-a.y)*(b.y-a.y))/ll,0.,1.):0;
    return std::sqrt(d2(p,{a.x+t*(b.x-a.x),a.y+t*(b.y-a.y)}));
}
struct Object {
    int net,layer,kind; // 0 polygon copper, 1 capsule copper, 2 drill, 3 keepout, 4 track-only keepout
    bool pad;
    double clearance,r,x0,y0,x1,y1;
    std::vector<Pt> pts;
    double distance(Pt p) const {
        if(kind==1 || kind==2) return segmentDistance(p,pts[0],pts[1])-r;
        bool inside=false; double dist=1e20;
        for(size_t i=0,j=pts.size()-1;i<pts.size();j=i++) {
            Pt a=pts[j],b=pts[i];
            if((a.y>p.y)!=(b.y>p.y) && p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x) inside=!inside;
            dist=std::min(dist,segmentDistance(p,a,b));
        }
        return inside ? -dist:dist;
    }
};
struct Router {
    double width,height,grid,maxClear=.3,safetyScale=.72; int bw,bh;
    std::vector<Object> objects;
    std::vector<std::vector<int>> bins;
    Router(double w,double h,double g):width(w),height(h),grid(g),bw(int(std::ceil(w))+1),bh(int(std::ceil(h))+1),bins(bw*bh*6) {}
    void add(Object o) {
        o.x0=o.y0=1e20; o.x1=o.y1=-1e20;
        for(auto p:o.pts) { o.x0=std::min(o.x0,p.x-o.r); o.y0=std::min(o.y0,p.y-o.r); o.x1=std::max(o.x1,p.x+o.r); o.y1=std::max(o.y1,p.y+o.r); }
        maxClear=std::max(maxClear,o.clearance); int index=objects.size(); objects.push_back(o);
        for(int y=std::max(0,int(std::floor(o.y0)));y<=std::min(bh-1,int(std::floor(o.y1)));++y)
            for(int x=std::max(0,int(std::floor(o.x0)));x<=std::min(bw-1,int(std::floor(o.x1)));++x) bins[(o.layer*bh+y)*bw+x].push_back(index);
    }
    bool clear(Pt p,int layer,int net,int secondary,double radius,double clearance,double drill,bool via,bool margin=true) const {
        double safety=margin ? std::max(grid*safetyScale,0.0005):0.0005;
        if(p.x<.3+radius+safety || p.y<.3+radius+safety || p.x>width-.3-radius-safety || p.y>height-.3-radius-safety) return false;
        // Search bins by the largest relevant rule, including large clearance classes.
        double reach=radius+std::max(clearance,maxClear)+safety+.6;
        int x0=std::max(0,int(std::floor(p.x-reach))),x1=std::min(bw-1,int(std::floor(p.x+reach)));
        int y0=std::max(0,int(std::floor(p.y-reach))),y1=std::min(bh-1,int(std::floor(p.y+reach)));
        for(int y=y0;y<=y1;++y) for(int x=x0;x<=x1;++x) for(int index:bins[(layer*bh+y)*bw+x]) {
            const auto &o=objects[index]; bool own=(o.net==net || (secondary>0 && o.net==secondary));
            if(o.kind==4 && via) continue; // kind 4: keepout for tracks only (vias may pass)
            if(own && !(via && (o.pad || o.kind==2))) continue;
            double need=radius+std::max(clearance,o.clearance)+safety;
            if(o.kind==2) {
                if(!via && own) continue;
                need=via ? std::max(drill/2+.25,radius+.3)+safety:radius+.3+safety;
            } else if(o.kind==3 || o.kind==4) need=radius+safety;
            else if(via && own && o.pad) need=radius+.10+safety;
            if(p.x<o.x0-need || p.x>o.x1+need || p.y<o.y0-need || p.y>o.y1+need) continue;
            if(o.distance(p)<need-1e-8) return false;
        }
        return true;
    }
};
struct State {float f,g; int id; bool operator<(const State &b) const { return f>b.f; }};
extern "C" {
void* router_new(double w,double h,double g) { return new Router(w,h,g); }
void router_free(void* ptr) {delete static_cast<Router*>(ptr);}
// Optional: grid-relative safety margin for clear(); default .72. Smaller values let 0.4 mm pitch pins escape at 0.2/0.2 rules.
void router_set_safety(void* ptr,double scale) {static_cast<Router*>(ptr)->safetyScale=scale;}
void router_poly(void* ptr,int net,int layer,double clearance,const double* xy,int n,int kind,int pad) {
    Object o{}; o.net=net;o.layer=layer;o.clearance=clearance;o.kind=kind;o.pad=pad;
    for(int i=0;i<n;++i) o.pts.push_back({xy[2*i],xy[2*i+1]});
    if(n>2) static_cast<Router*>(ptr)->add(o);
}
void router_segment(void* ptr,int net,int layer,double clearance,double radius,double ax,double ay,double bx,double by,int kind) {
    Object o{};o.net=net;o.layer=layer;o.clearance=clearance;o.r=radius;o.kind=kind;o.pts={{ax,ay},{bx,by}};
    static_cast<Router*>(ptr)->add(o);
}
int router_clear_via(void* ptr,int net,double diameter,double clearance,double drill,double x,double y) {
    auto &r=*static_cast<Router*>(ptr);
    for(int l=0;l<6;++l) if(!r.clear({x,y},l,net,-1,diameter/2,clearance,drill,true)) return 0;
    return 1;
}
int router_clear_segment(void* ptr,int net,int secondary,int layer,double radius,double clearance,double ax,double ay,double bx,double by) {
    auto &r=*static_cast<Router*>(ptr); int steps=std::max(1,int(std::ceil(std::hypot(bx-ax,by-ay)/(r.grid*.5))));
    for(int i=0;i<=steps;++i) if(!r.clear({ax+(bx-ax)*i/steps,ay+(by-ay)*i/steps},layer,net,secondary,radius,clearance,0,false,true)) return 0;
    return 1;
}
// source/target arrays contain global grid coordinates x,y,layer. Output follows source to target.
// Returns path count; 0 means no legal path, -1 expansion limit, -2 deadline, -3 output too small.
int router_search(void* ptr,int net,int secondary,double width,double clearance,double via,double drill,
                  const int* sources,int ns,const int* targets,int nt,int layers,double viaCost,int expansionLimit,
                  double seconds,double padding,int* output,int capacity,int* expanded) {
    auto &r=*static_cast<Router*>(ptr); double g=r.grid;
    int minx=100000,miny=100000,maxx=0,maxy=0;
    for(auto v:{std::pair<const int*,int>{sources,ns},{targets,nt}}) for(int i=0;i<v.second;++i) {
        minx=std::min(minx,v.first[3*i]);maxx=std::max(maxx,v.first[3*i]);miny=std::min(miny,v.first[3*i+1]);maxy=std::max(maxy,v.first[3*i+1]);
    }
    int x0=std::max(0,minx-int(padding/g)),y0=std::max(0,miny-int(padding/g));
    int x1=std::min(int(r.width/g),maxx+int(padding/g)),y1=std::min(int(r.height/g),maxy+int(padding/g));
    int w=x1-x0+1,h=y1-y0+1,n=w*h*6;
    if(ns<=0 || nt<=0 || w<=0 || h<=0) return 0;
    std::vector<float> best(size_t(n)*9,std::numeric_limits<float>::infinity());
    std::vector<int> previous(size_t(n)*9,-1);
    std::vector<int8_t> open(n,-1),viaOpen(w*h,-1),goal(n,0);
    auto cell=[&](int x,int y,int l){return (l*h+(y-y0))*w+(x-x0);};
    auto decode=[&](int c,int &x,int &y,int &l){x=c%w+x0;c/=w;y=c%h+y0;l=c/h;};
    int gx0=100000,gy0=100000,gx1=0,gy1=0;
    for(int i=0;i<nt;++i) {
        int x=targets[3*i],y=targets[3*i+1],l=targets[3*i+2];goal[cell(x,y,l)]=1;
        gx0=std::min(gx0,x);gy0=std::min(gy0,y);gx1=std::max(gx1,x);gy1=std::max(gy1,y);
    }
    auto heuristic=[&](int x,int y){double dx=std::max({gx0-x,x-gx1,0}),dy=std::max({gy0-y,y-gy1,0});return float((std::max(dx,dy)+.41421356237*std::min(dx,dy))*1.04);};
    auto allowed=[&](int x,int y,int l){int c=cell(x,y,l);if(open[c]<0) open[c]=r.clear({x*g,y*g},l,net,secondary,width/2,clearance,drill,false);return open[c]!=0;};
    std::priority_queue<State> queue;
    for(int i=0;i<ns;++i) {
        int x=sources[3*i],y=sources[3*i+1],l=sources[3*i+2];
        if(!(layers&(1<<l)) || !allowed(x,y,l)) continue;
        int s=cell(x,y,l)*9+8;best[s]=0;queue.push({heuristic(x,y),0,s});
    }
    const int dx[8]={1,1,0,-1,-1,-1,0,1},dy[8]={0,1,1,1,0,-1,-1,-1};
    auto begin=std::chrono::steady_clock::now(); *expanded=0;
    while(!queue.empty()) {
        State st=queue.top();queue.pop();if(st.g>best[st.id]+1e-5) continue;
        int c=st.id/9,d=st.id%9,x,y,l;decode(c,x,y,l);
        if(goal[c]) {
            std::vector<int> path;
            for(int id=st.id;id>=0;id=previous[id]) path.push_back(id/9);
            if(int(path.size())>capacity) return -3;
            int i=0;for(auto it=path.rbegin();it!=path.rend();++it,++i) decode(*it,output[3*i],output[3*i+1],output[3*i+2]);
            return int(path.size());
        }
        if(++*expanded>expansionLimit) return -1;
        if((*expanded&4095)==0 && std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count()>seconds) return -2;
        auto push=[&](int xx,int yy,int ll,int nd,float ng){int id=cell(xx,yy,ll)*9+nd;if(ng<best[id]) {best[id]=ng;previous[id]=st.id;queue.push({ng+heuristic(xx,yy),ng,id});}};
        for(int nd=0;nd<8;++nd) {
            int turn=d==8?0:std::min(std::abs(nd-d),8-std::abs(nd-d));if(turn>2) continue;
            int xx=x+dx[nd],yy=y+dy[nd];if(xx<x0||xx>x1||yy<y0||yy>y1||!allowed(xx,yy,l)) continue;
            // Inflation by half a diagonal grid step covers the complete segment sweep.
            float step=(nd%2?1.41421356f:1.f);float preference=(nd%2==0 && ((l%2==0)?dy[nd]!=0:dx[nd]!=0))?.05f:0;
            push(xx,yy,l,nd,st.g+step+preference+.10f*turn*turn);
        }
        if(via>0) {
            int k=(y-y0)*w+x-x0;
            if(viaOpen[k]<0) {
                viaOpen[k]=1;
                for(int ll=0;ll<6;++ll) if(!r.clear({x*g,y*g},ll,net,secondary,via/2,clearance,drill,true)) {viaOpen[k]=0;break;}
            }
            if(viaOpen[k]) for(int ll=0;ll<6;++ll) if(ll!=l && (layers&(1<<ll)) && allowed(x,y,ll)) push(x,y,ll,8,st.g+float(viaCost/g));
        }
    }
    return 0;
}
}
