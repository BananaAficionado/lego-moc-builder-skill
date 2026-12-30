// small instanced path tracer. LDraw axes (y down).
#include <vector>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <omp.h>
using namespace std;
typedef float F;
struct V{F x,y,z;V(){}V(F a):x(a),y(a),z(a){}V(F a,F b,F c):x(a),y(b),z(c){}F&operator[](int i){return (&x)[i];}F operator[](int i)const{return (&x)[i];}};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}static inline V operator*(V a,F b){return{a.x*b,a.y*b,a.z*b};}
static inline V&operator+=(V&a,V b){a=a+b;return a;}
static inline F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V norm(V a){return a*(1.f/sqrtf(max(1e-20f,dot(a,a))));}static inline F lum(V a){return .3f*a.x+.59f*a.y+.11f*a.z;}static inline F mx(V a){return max(a.x,max(a.y,a.z));}
static inline V vmin(V a,V b){return{min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}static inline V vmax(V a,V b){return{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
struct Rng{uint64_t s;Rng(uint64_t x){s=x*0x9E3779B97F4A7C15ull+0x1234567;next();next();}uint32_t next(){s^=s<<13;s^=s>>7;s^=s<<17;return (uint32_t)((s*0x2545F4914F6CDD1Dull)>>32);}F f(){return (next()>>8)*(1.f/16777216.f);}};
struct Node{V lo;int l;V hi;int n;};// n>0 leaf(start l,count n) else children l,l+1
struct Bvh{vector<Node>n;vector<int>id;
 void build(vector<V>&lo,vector<V>&hi,int leaf){int N=lo.size();id.resize(N);for(int i=0;i<N;i++)id[i]=i;n.clear();n.reserve(2*N+2);n.push_back({});if(N==0){n[0].lo=V(1e9f);n[0].hi=V(-1e9f);n[0].l=0;n[0].n=1;n[0].n=0;return;}rec(0,0,N,lo,hi,leaf);}
 void rec(int k,int a,int b,vector<V>&lo,vector<V>&hi,int leaf){V L(1e30f),H(-1e30f),cl(1e30f),ch(-1e30f);for(int i=a;i<b;i++){int j=id[i];L=vmin(L,lo[j]);H=vmax(H,hi[j]);V c=(lo[j]+hi[j])*.5f;cl=vmin(cl,c);ch=vmax(ch,c);}
  n[k].lo=L;n[k].hi=H;n[k].l=a;n[k].n=b-a;if(b-a<=leaf)return;F best=1e30f;int bx=-1,bs=0;const int B=16;
  for(int x=0;x<3;x++){F e=ch[x]-cl[x];if(e<1e-6f)continue;V bl[B],bh[B];int bc[B]={0};for(int i=0;i<B;i++){bl[i]=V(1e30f);bh[i]=V(-1e30f);}
   for(int i=a;i<b;i++){int j=id[i];F c=(lo[j][x]+hi[j][x])*.5f;int q=min(B-1,(int)((c-cl[x])/e*B));bc[q]++;bl[q]=vmin(bl[q],lo[j]);bh[q]=vmax(bh[q],hi[j]);}
   F ar[B];int ac[B];V l(1e30f),h(-1e30f);int c=0;auto A=[](V l,V h){V d=h-l;return d.x<0?0:d.x*d.y+d.y*d.z+d.z*d.x;};for(int i=B-1;i>0;i--){l=vmin(l,bl[i]);h=vmax(h,bh[i]);c+=bc[i];ar[i]=A(l,h);ac[i]=c;}
   l=V(1e30f);h=V(-1e30f);c=0;for(int i=0;i<B-1;i++){l=vmin(l,bl[i]);h=vmax(h,bh[i]);c+=bc[i];if(!c||!ac[i+1])continue;F s=A(l,h)*c+ar[i+1]*ac[i+1];if(s<best){best=s;bx=x;bs=i;}}}
  int m;if(bx<0){m=(a+b)/2;}else{F e=ch[bx]-cl[bx];auto it=partition(id.begin()+a,id.begin()+b,[&](int j){F c=(lo[j][bx]+hi[j][bx])*.5f;return min(B-1,(int)((c-cl[bx])/e*B))<=bs;});m=it-id.begin();if(m==a||m==b)m=(a+b)/2;}
  int c=n.size();n.push_back({});n.push_back({});n[k].l=c;n[k].n=0;rec(c,a,m,lo,hi,leaf);rec(c+1,m,b,lo,hi,leaf);}
};
struct Tri{V a,e1,e2;};
struct TriS{V n[3];V en[3];int ef;int mat;V g;};// vertex normals, neighbour edge normals, edge flags
struct Mesh{vector<Tri>t;vector<TriS>s;Bvh b;V lo,hi;};
struct Inst{int m;F M[12],I[12];int mat;int id;};
struct Mat{int type;V c;F rough;F f0;V e;int nee;F bump;F p1;};
struct Light{int type;V p,u,v,n;V e;F r;F c0,c1;int grp;F pw;};
static vector<Mesh>G;static vector<Inst>Is;static vector<Mat>Ms;static vector<Light>Ls;static Bvh Top;
static int ew,eh;static vector<V>Env;static vector<F>ec,er;static F esum;static F eyaw=0;
static F bevel=.35f;static F clampI=12;
static inline V tp(const F*M,V p){return{M[0]*p.x+M[1]*p.y+M[2]*p.z+M[3],M[4]*p.x+M[5]*p.y+M[6]*p.z+M[7],M[8]*p.x+M[9]*p.y+M[10]*p.z+M[11]};}
static inline V td(const F*M,V p){return{M[0]*p.x+M[1]*p.y+M[2]*p.z,M[4]*p.x+M[5]*p.y+M[6]*p.z,M[8]*p.x+M[9]*p.y+M[10]*p.z};}
static inline V tn(const F*I,V p){return{I[0]*p.x+I[4]*p.y+I[8]*p.z,I[1]*p.x+I[5]*p.y+I[9]*p.z,I[2]*p.x+I[6]*p.y+I[10]*p.z};}
extern "C"{
void pt_reset(){G.clear();Is.clear();Ms.clear();Ls.clear();Env.clear();}
int pt_mesh(int n,const F*v,const F*vn,const F*en,const int*ef,const int*mat){G.push_back({});Mesh&m=G.back();m.t.resize(n);m.s.resize(n);vector<V>lo(n),hi(n);m.lo=V(1e30f);m.hi=V(-1e30f);vector<Tri>t(n);
 for(int i=0;i<n;i++){const V*p=(const V*)(v+9*i);t[i]={p[0],p[1]-p[0],p[2]-p[0]};lo[i]=vmin(p[0],vmin(p[1],p[2]));hi[i]=vmax(p[0],vmax(p[1],p[2]));m.lo=vmin(m.lo,lo[i]);m.hi=vmax(m.hi,hi[i]);}
 m.b.build(lo,hi,3);for(int i=0;i<n;i++){int j=m.b.id[i];m.t[i]=t[j];TriS&s=m.s[i];memcpy(s.n,vn+9*j,36);memcpy(s.en,en+9*j,36);s.ef=ef[j];s.mat=mat[j];s.g=norm(cross(t[j].e1,t[j].e2));}return G.size()-1;}
void pt_inst(int n,const int*mesh,const F*M,const F*I,const int*mat){for(int i=0;i<n;i++){Inst q;q.m=mesh[i];memcpy(q.M,M+12*i,48);memcpy(q.I,I+12*i,48);q.mat=mat[i];q.id=Is.size();Is.push_back(q);}}
void pt_mats(int n,const F*a){Ms.resize(n);for(int i=0;i<n;i++){const F*p=a+16*i;Ms[i]={(int)p[0],V(p[1],p[2],p[3]),p[4],p[5],V(p[6],p[7],p[8]),(int)p[9],p[10],p[11]};}}
void pt_lights(int n,const F*a){Ls.clear();for(int i=0;i<n;i++){const F*p=a+20*i;Light l;l.type=(int)p[0];l.p=V(p[1],p[2],p[3]);l.u=V(p[4],p[5],p[6]);l.v=V(p[7],p[8],p[9]);l.n=V(p[10],p[11],p[12]);l.e=V(p[13],p[14],p[15]);l.r=p[16];l.c0=p[17];l.c1=p[18];l.grp=(int)p[19];Ls.push_back(l);}}
void pt_env(int w,int h,const F*a){ew=w;eh=h;Env.assign((V*)a,(V*)a+w*h);er.assign(h+1,0);ec.assign((size_t)(w+1)*h,0);for(int y=0;y<h;y++){F s=sinf((y+.5f)*M_PI/h);F c=0;for(int x=0;x<w;x++){ec[y*(w+1)+x]=c;c+=lum(Env[y*w+x])*s+1e-7f;}ec[y*(w+1)+w]=c;er[y+1]=er[y]+c;}esum=er[h];}
void pt_opt(F b,F c){bevel=b;clampI=c;}
void pt_build(){vector<V>lo,hi;for(auto&q:Is){Mesh&m=G[q.m];V L(1e30f),H(-1e30f);for(int k=0;k<8;k++){V c(k&1?m.hi.x:m.lo.x,k&2?m.hi.y:m.lo.y,k&4?m.hi.z:m.lo.z);V w=tp(q.M,c);L=vmin(L,w);H=vmax(H,w);}lo.push_back(L);hi.push_back(H);}
 Top.build(lo,hi,1);}
}
static inline V env(V d){F u=atan2f(d.z,d.x)*(F)(.5/M_PI)+.5f,v=acosf(max(-1.f,min(1.f,-d.y)))*(F)(1/M_PI);F x=u*ew-.5f,y=v*eh-.5f;int x0=floorf(x),y0=floorf(y);F fx=x-x0,fy=y-y0;auto g=[&](int a,int b){a=(a%ew+ew)%ew;b=max(0,min(eh-1,b));return Env[b*ew+a];};return (g(x0,y0)*(1-fx)+g(x0+1,y0)*fx)*(1-fy)+(g(x0,y0+1)*(1-fx)+g(x0+1,y0+1)*fx)*fy;}
static inline V envsample(Rng&r,V&d,F&pdf){F a=r.f()*esum;int y=upper_bound(er.begin(),er.end(),a)-er.begin()-1;y=max(0,min(eh-1,y));F*c=&ec[y*(ew+1)];F b=r.f()*c[ew];int x=upper_bound(c,c+ew+1,b)-c-1;x=max(0,min(ew-1,x));F th=(y+r.f())*M_PI/eh,ph=((x+r.f())/ew-.5f)*2*M_PI;F s=sinf(th);d=V(s*cosf(ph),-cosf(th),s*sinf(ph));F s0=sinf((y+.5f)*M_PI/eh);
 pdf=(c[x+1]-c[x])/esum/( (2*M_PI/ew)*(M_PI/eh)*max(1e-4f,s0));return Env[y*ew+x];}
struct Hit{F t,u,v;int inst,tri;};
static inline bool slab(const Node&n,V o,V id,F tm,F&t0){F a=(n.lo.x-o.x)*id.x,b=(n.hi.x-o.x)*id.x;F lo=min(a,b),hi=max(a,b);a=(n.lo.y-o.y)*id.y;b=(n.hi.y-o.y)*id.y;lo=max(lo,min(a,b));hi=min(hi,max(a,b));a=(n.lo.z-o.z)*id.z;b=(n.hi.z-o.z)*id.z;lo=max(lo,min(a,b));hi=min(hi,max(a,b));t0=lo;return hi>=max(lo,0.f)&&lo<tm;}
static inline V sinv(V d){auto f=[](F x){return 1.f/(fabsf(x)<1e-12f?(x<0?-1e-12f:1e-12f):x);};return V(f(d.x),f(d.y),f(d.z));}
static inline bool triHit(const Tri&t,V o,V d,F tm,F&T,F&U,F&W){V p=cross(d,t.e2);F det=dot(t.e1,p);if(fabsf(det)<1e-12f)return false;F i=1/det;V s=o-t.a;F u=dot(s,p)*i;if(u<0||u>1)return false;V q=cross(s,t.e1);F v=dot(d,q)*i;if(v<0||u+v>1)return false;F tt=dot(t.e2,q)*i;if(tt<=0||tt>=tm)return false;T=tt;U=u;W=v;return true;}
template<class L>static inline void walk(const Bvh&b,V o,V d,F&tm,L leaf){if(b.id.empty())return;V id=sinv(d);int st[64],sp=0;int k=0;F t0;if(!slab(b.n[0],o,id,tm,t0))return;while(1){const Node&n=b.n[k];if(n.n){if(leaf(n.l,n.n))return;}else{F a,c;bool h1=slab(b.n[n.l],o,id,tm,a),h2=slab(b.n[n.l+1],o,id,tm,c);if(h1&&h2){if(a<c){st[sp++]=n.l+1;k=n.l;}else{st[sp++]=n.l;k=n.l+1;}continue;}if(h1){k=n.l;continue;}if(h2){k=n.l+1;continue;}}
  if(!sp)return;k=st[--sp];}}
static bool isect(V o,V d,Hit&h){h.inst=-1;walk(Top,o,d,h.t,[&](int a,int c){for(int i=a;i<a+c;i++){int q=Top.id[i];Inst&I=Is[q];Mesh&m=G[I.m];V O=tp(I.I,o),D=td(I.I,d);walk(m.b,O,D,h.t,[&](int a2,int c2){for(int j=a2;j<a2+c2;j++){F t,u,v;if(triHit(m.t[j],O,D,h.t,t,u,v)){h.t=t;h.u=u;h.v=v;h.inst=q;h.tri=j;}}return false;});}return false;});return h.inst>=0;}
static inline int matof(const Hit&h){int m=G[Is[h.inst].m].s[h.tri].mat;return m<0?Is[h.inst].mat:m;}
// transmittance along a shadow ray
static V vis(V o,V d,F tm){V T(1);F t=tm;bool blocked=false;walk(Top,o,d,t,[&](int a,int c){for(int i=a;i<a+c;i++){int q=Top.id[i];Inst&I=Is[q];Mesh&m=G[I.m];V O=tp(I.I,o),D=td(I.I,d);walk(m.b,O,D,t,[&](int a2,int c2){for(int j=a2;j<a2+c2;j++){F tt,u,v;if(triHit(m.t[j],O,D,t,tt,u,v)){int k=m.s[j].mat;const Mat&M=Ms[k<0?I.mat:k];if(M.type==1){T=T*M.c;if(mx(T)<.004f){blocked=true;return true;}}else if(M.type==2&&M.nee)continue;else if(M.type==3)continue;else{blocked=true;return true;}}}return false;});if(blocked)return true;}return false;});return blocked?V(0):T;}
static inline void frame(V n,V&a,V&b){F s=n.z>=0?1:-1;F q=-1/(s+n.z),r=n.x*n.y*q;a=V(1+s*n.x*n.x*q,s*r,-s*n.x);b=V(r,s+n.y*n.y*q,-n.y);}
static inline V cosS(V n,Rng&r){F a=r.f(),b=2*M_PI*r.f();F q=sqrtf(a);V u,v;frame(n,u,v);return norm(u*(q*cosf(b))+v*(q*sinf(b))+n*sqrtf(max(0.f,1-a)));}
static inline V ggxH(V n,F al,Rng&r){F a=r.f(),b=2*M_PI*r.f();F c=sqrtf((1-a)/(1+(al*al-1)*a)),s=sqrtf(max(0.f,1-c*c));V u,v;frame(n,u,v);return norm(u*(s*cosf(b))+v*(s*sinf(b))+n*c);}
static inline F ggxD(F c,F al){F a2=al*al,q=c*c*(a2-1)+1;return a2/((F)M_PI*q*q);}
static inline F schl(F f0,F c){F x=1-c;x=max(0.f,x);F x2=x*x;return f0+(1-f0)*x2*x2*x;}
static inline F hash3(int x,int y,int z){uint32_t h=x*374761393u+y*668265263u+z*2147483647u;h=(h^(h>>13))*1274126177u;h^=h>>16;return (h&0xffffff)/16777216.f;}
static F noise(V p){int x=floorf(p.x),y=floorf(p.y),z=floorf(p.z);F fx=p.x-x,fy=p.y-y,fz=p.z-z;auto s=[](F t){return t*t*(3-2*t);};fx=s(fx);fy=s(fy);fz=s(fz);auto L=[](F a,F b,F t){return a+(b-a)*t;};return L(L(L(hash3(x,y,z),hash3(x+1,y,z),fx),L(hash3(x,y+1,z),hash3(x+1,y+1,z),fx),fy),L(L(hash3(x,y,z+1),hash3(x+1,y,z+1),fx),L(hash3(x,y+1,z+1),hash3(x+1,y+1,z+1),fx),fy),fz);}
struct Surf{V p,n,g;int mat;V alb;};
static void surf(const Hit&h,V o,V d,Surf&s,Rng&r){Inst&I=Is[h.inst];Mesh&m=G[I.m];const TriS&q=m.s[h.tri];const Tri&t=m.t[h.tri];s.p=o+d*h.t;V g=norm(tn(I.I,q.g));if(dot(g,d)>0)g=g*-1.f;s.g=g;s.mat=q.mat<0?I.mat:q.mat;const Mat&M=Ms[s.mat];
 F w=1-h.u-h.v;V n=q.n[0]*w+q.n[1]*h.u+q.n[2]*h.v;
 if(bevel>0&&q.ef){V P=t.e1*h.u+t.e2*h.v;V c[3]={V(0),t.e1,t.e2};for(int e=0;e<3;e++)if(q.ef>>e&1){V a=c[e],b=c[(e+1)%3];V ab=norm(b-a);V ap=P-a;F dd=sqrtf(max(0.f,dot(ap,ap)-dot(ap,ab)*dot(ap,ab)));if(dd<bevel){F k=1-dd/bevel;n=n*(1-.5f*k)+q.en[e]*(.5f*k);}}}
 n=norm(tn(I.I,n));if(dot(n,g)<0)n=n*-1.f;
 if(M.bump>0){V P=s.p*M.p1;F e=.3f;F a=noise(P);n=norm(n+V(noise(P+V(e,0,0))-a,noise(P+V(0,e,0))-a,noise(P+V(0,0,e))-a)*(-M.bump));}
 if(M.type==0){n=norm(n+V(hash3(h.inst,11,2)-.5f,hash3(h.inst,5,9)-.5f,hash3(h.inst,8,4)-.5f)*.018f);}
 F c=dot(n,d);if(c>-.02f){n=norm(n+d*(-c-.03f));}
 s.n=n;s.alb=M.c;
 if(M.type!=1&&M.type!=3){F v=hash3(h.inst*7+1,3,5);s.alb=M.c*(1+.05f*(v-.5f));}
}
static inline F cone(const Light&l,V d){F c=dot(d*-1.f,l.n);if(l.c0<=-1)return 1;if(c<=l.c1)return 0;F t=min(1.f,(c-l.c1)/(l.c0-l.c1));return t*t*(3-2*t);}
// one light picked in proportion to its unshadowed contribution; grp mask chooses which lights count
static V direct(V p,V n,V wo,V alb,F al,F f0,Rng&r,int mask,V*un=0){int N=Ls.size();if(!N)return V(0);F W=0;int pick=-1;F pw=0;for(int i=0;i<N;i++){const Light&l=Ls[i];if(!(mask>>l.grp&1))continue;F w;if(l.type==2){w=lum(l.e)*max(0.f,dot(n,l.n*-1.f))+1e-6f*lum(l.e);}else{V d=l.p-p;F q=dot(d,d);V dn=d*(1/sqrtf(q));F c=dot(n,dn);if(l.type==0){if(c<-.1f)continue;w=lum(l.e)*(max(0.f,c)+.05f)/(q+l.r*l.r)*cone(l,dn);}else{F cl=-dot(dn,l.n);F ar=4*sqrtf(dot(l.u,l.u)*dot(l.v,l.v));w=lum(l.e)*(max(0.f,c)+.1f)*(max(0.f,cl)+.05f)*ar/(q+ar);}}
  if(w<=0)continue;W+=w;if(r.f()*W<w){pick=i;pw=w;}}
 if(pick<0)return V(0);const Light&l=Ls[pick];F inv=W/pw;V d;F tm=1e9f;V Le;if(l.type==2){V u,v;V m=l.n*-1.f;frame(m,u,v);F a=2*M_PI*r.f(),b=sqrtf(r.f())*l.r;d=norm(m+u*(b*cosf(a))+v*(b*sinf(a)));Le=l.e;}
 else if(l.type==0){F z=1-2*r.f(),a=2*M_PI*r.f(),s=sqrtf(1-z*z);V q=l.p+V(s*cosf(a),s*sinf(a),z)*l.r;d=q-p;F D=sqrtf(dot(d,d));d=d*(1/D);tm=D-l.r*1.02f;if(tm<0)return V(0);Le=l.e*(cone(l,d)/(D*D));}// e = intensity
 else{V q=l.p+l.u*(2*r.f()-1)+l.v*(2*r.f()-1);d=q-p;F D=sqrtf(dot(d,d));d=d*(1/D);tm=D-.2f;F cl=-dot(d,l.n);if(cl<=0)return V(0);F ar=4*sqrtf(dot(l.u,l.u)*dot(l.v,l.v));Le=l.e*(cl*ar/(D*D));}
 F c=dot(n,d);if(c<=0)return V(0);V f=alb*(F)(1/M_PI);if(al>0){V h=norm(d+wo);F nh=max(0.f,dot(n,h)),vh=max(0.f,dot(wo,h)),nv=max(.05f,dot(n,wo));F a=l.type==0?min(1.f,al+l.r/(2*tm+1)):al;F Fr=schl(f0,vh);F k=al/2;F g=1/((nv*(1-k)+k)*(c*(1-k)+k)*4);f=f*(1-Fr)+V(Fr*ggxD(nh,a)*g);}
 V L=Le*f*(c*inv);if(un)*un=L;if(mx(L)<=0)return V(0);return L*vis(p+n*.08f,d,tm-.1f);}
// path radiance. first: 0 camera. out: diffuse/spec split and features
struct Out{V dif,spe,alb,nor;F dep;F alpha;V catv,catu,extra;int id;};
static V trace(V o,V d,Rng&r,int depth0,bool spec,Out*out,int maxd){V L(0),T(1);bool sp=spec;bool prim=out!=0;int chan=0;/*0 dif 1 spe*/bool seen=false;F lastA=0;
 for(int b=depth0;b<maxd;b++){Hit h;h.t=1e9f;bool hit=isect(o,d,h);auto add=[&](V c){c=T*c;if(!prim||b>0){F m=mx(c);if(m>clampI)c=c*(clampI/m);}L+=c;if(out){if(chan)out->spe+=c;else out->dif+=c;}};
  if(!hit){if(out&&!seen&&b==0){out->alpha=0;out->dep=1e9f;return L;}if(sp)add(env(d));return L;}
  Surf s;surf(h,o,d,s,r);const Mat&M=Ms[s.mat];
  if(M.type==2){if(out&&!seen){out->alb=V(1);out->nor=s.n;out->dep=h.t;out->alpha=1;out->id=s.mat;seen=true;}F c=1;if(sp||!M.nee){V e=M.e;if(M.p1>0)e=e*powf(fabsf(dot(s.n,d)),M.p1);add(e*c);}return L;}
  if(M.type==3){V n=V(0,-1,0);V p=s.p;if(out&&b==0){out->alpha=0;out->dep=h.t;V l;F pdf;V e=envsample(r,l,pdf);F c=dot(n,l);V U(0),W(0);if(c>0){U=e*(c/pdf/M_PI);W=U*vis(p+n*.1f,l,1e9f);}V un(0);V dl=direct(p,n,d*-1.f,V(1),0,0,r,1,&un);U+=un;W+=dl;V cd=cosS(n,r);Hit q;q.t=1e9f;if(isect(p+n*.1f,cd,q)&&Ms[matof(q)].type!=3)W+=trace(p+n*.1f,cd,r,1,false,0,4);out->catu=U;out->catv=W;
    V ex=direct(p,n,d*-1.f,V(1),0,0,r,2);if(M.f0>0){V hh=ggxH(n,M.rough,r);V rd=d-hh*(2*dot(d,hh));if(rd.y<0){Hit k;k.t=1e9f;F fr=schl(M.f0,fabsf(dot(d,hh)));V rp=p+n*.1f;if(isect(rp,rd,k)&&Ms[matof(k)].type!=3){V c2=trace(rp,rd,r,1,true,0,4);V bg=env(rd);out->spe+=(c2-bg)*fr;}}}out->extra=ex;return L;}
   V l;F pdf;V e=envsample(r,l,pdf);F c=dot(n,l);V E(0);if(c>0)E=e*(c/pdf/M_PI)*vis(p+n*.1f,l,1e9f);E+=direct(p,n,d*-1.f,V(1),0,0,r,3);if(out&&!seen){out->alb=M.c;out->nor=n;out->dep=h.t;out->alpha=1;seen=true;}add(E*M.c);return L;}
  V wo=d*-1.f;F nv=max(1e-3f,dot(s.n,wo));
  if(M.type==1){F f=schl(M.f0,nv);F p=max(f,.15f);if(b>3)p=f;if(r.f()<p){T=T*(f/p);V hh=ggxH(s.n,M.rough,r);d=norm(d-hh*(2*dot(d,hh)));if(dot(d,s.g)<0)return L;o=s.p+s.g*.06f;sp=true;if(!seen&&out){chan=1;}}
   else{T=T*M.c*((1-f)/(1-p));o=s.p+d*.03f-s.g*.02f;if(out&&!seen&&b==0){out->nor=s.n;out->alb=V(1);}if(b>9)return L;maxd=min(maxd+1,14);}
   if(out&&!seen){out->alpha=1;if(out->dep==0){out->dep=h.t;out->nor=s.n;out->alb=V(1);out->id=s.mat;}if(chan)seen=true;}if(mx(T)<.003f)return L;continue;}
  bool metal=M.type==4;F al=M.rough;V alb=s.alb;
  if(out&&!seen){bool thr=out->dep!=0;if(!thr){out->alb=metal?V(1):alb;out->nor=s.n;out->dep=h.t;out->id=s.mat;}out->alpha=1;seen=true;if(thr){out->alb=V(1);chan=0;}else if(!metal){/*demod later*/}}
  // light list
  V dl=metal?direct(s.p,s.n,wo,V(0),max(al,.05f),.9f,r,3)*alb:direct(s.p,s.n,wo,alb,al,M.f0,r,3);add(dl);
  F f=metal?1:schl(M.f0,nv);F p=metal?1:min(.9f,max(f,b==0?.25f:.08f));
  if(!metal){V l;F pdf;V e=envsample(r,l,pdf);F c=dot(s.n,l);if(c>0&&dot(s.g,l)>0){V v=vis(s.p+s.g*.06f,l,1e9f);add(e*v*alb*(c*(1-f)/(pdf*(F)M_PI)));}}
  if(r.f()<p){T=T*(f/p);if(metal)T=T*alb;V hh=ggxH(s.n,al,r);d=norm(d-hh*(2*dot(d,hh)));if(dot(d,s.g)<=0)return L;o=s.p+s.g*.06f;sp=true;if(al>.03f){/*nee lights already counted*/}if(out&&b==0&&!metal)chan=1;}
  else{T=T*alb*((1-f)/(1-p));d=cosS(s.n,r);if(dot(d,s.g)<=0)return L;o=s.p+s.g*.06f;sp=false;}
  if(b>1){F q=min(.95f,mx(T)*1.5f+.05f);if(r.f()>q)return L;T=T*(1/q);}
 }return L;}
extern "C" void pt_render(const F*cam,int W,int H,int x0,int y0,int x1,int y1,int spp,int seed,int maxd,F*buf){
 // cam: R(9) world->cam, C(3), f, cx, cy, aperture, focus. buf: per pixel 2 halves*(dif3 spe3)=12, alb3 nor3 dep alpha catv3 catu3 extra3 =17 , total 29
 V X(cam[0],cam[1],cam[2]),Y(cam[3],cam[4],cam[5]),Z(cam[6],cam[7],cam[8]),C(cam[9],cam[10],cam[11]);F f=cam[12],cx=cam[13],cy=cam[14],ap=cam[15],fo=cam[16];int w=x1-x0;const int K=29;
 #pragma omp parallel for schedule(dynamic,2)
 for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){F*q=buf+(size_t)K*((size_t)(y-y0)*w+(x-x0));Rng r((uint64_t)seed*1000003ull+(uint64_t)y*W*4+x*3+1);
  for(int s=0;s<spp;s++){F jx=r.f()+r.f()-1,jy=r.f()+r.f()-1;F u=(x+.5f+jx*.8f-cx)/f,v=(y+.5f+jy*.8f-cy)/f;V d=X*u+Y*v+Z;V o=C;if(ap>0){V fp=C+d*fo;F a=2*M_PI*r.f(),b=ap*sqrtf(r.f());o=C+X*(b*cosf(a))+Y*(b*sinf(a));d=fp-o;}d=norm(d);
   Out O;memset(&O,0,sizeof O);trace(o,d,r,0,true,&O,maxd);int hh=(s&1)*6;auto cl=[](V c){for(int i=0;i<3;i++)if(!(c[i]>-1e4f&&c[i]<1e5f))c[i]=0;return c;};O.dif=cl(O.dif);O.spe=cl(O.spe);
   for(int k=0;k<3;k++){q[hh+k]+=O.dif[k];q[hh+3+k]+=O.spe[k];q[12+k]+=O.alb[k]*O.alpha;q[15+k]+=O.nor[k]*O.alpha;q[20+k]+=O.catv[k];q[23+k]+=O.catu[k];q[26+k]+=O.extra[k];}q[18]+=O.alpha>0?1.f/max(1.f,O.dep):0;q[19]+=O.alpha;}}
}
extern "C" void pt_pick(const F*cam,F px,F py,F*out){V X(cam[0],cam[1],cam[2]),Y(cam[3],cam[4],cam[5]),Z(cam[6],cam[7],cam[8]),C(cam[9],cam[10],cam[11]);V d=norm(X*((px-cam[13])/cam[12])+Y*((py-cam[14])/cam[12])+Z);Hit h;h.t=1e9f;out[0]=-1;if(isect(C,d,h)){V p=C+d*h.t;out[0]=h.inst;out[1]=p.x;out[2]=p.y;out[3]=p.z;out[4]=h.t;}}
// joint non-local means on N channels, guided by the other half and features
extern "C" void nlm(int W,int H,int nc,const F*A,const F*B,const F*VA,int nf,const F*Fe,const F*fs,int R,int P,F kc,F*out){
 #pragma omp parallel
 {vector<F>w0(W*H),w1(W*H),sum(W*H);
 #pragma omp single
 {memset(out,0,sizeof(F)*(size_t)W*H*(nc+1));}
 vector<F>acc((size_t)W*H*(nc+1),0.f);
 #pragma omp for schedule(dynamic,1)
 for(int dy=-R;dy<=R;dy++)for(int dx=-R;dx<=R;dx++){
  // per-pixel distance of B, weights applied to A
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){int xx=x+dx,yy=y+dy;F&o=w0[y*W+x];if(xx<0||yy<0||xx>=W||yy>=H){o=1e3f;continue;}size_t i=(size_t)y*W+x,j=(size_t)yy*W+xx;F s=0;for(int c=0;c<nc;c++){F d=B[i*nc+c]-B[j*nc+c];F va=VA[i*nc+c],vb=min(va,VA[j*nc+c]);s+=(d*d-(va+vb))/(1e-7f+kc*kc*(va+VA[j*nc+c]));}o=s/nc;}
  // box blur
  for(int y=0;y<H;y++){F s=0;for(int x=-P;x<=P;x++)s+=w0[y*W+max(0,min(W-1,x))];for(int x=0;x<W;x++){w1[y*W+x]=s;s+=w0[y*W+min(W-1,x+P+1)]-w0[y*W+max(0,x-P)];}}
  for(int x=0;x<W;x++)sum[x]=0;for(int y=-P;y<=P;y++)for(int x=0;x<W;x++)sum[x]+=w1[max(0,min(H-1,y))*W+x];
  F nn=1.f/((2*P+1)*(2*P+1));
  for(int y=0;y<H;y++){for(int x=0;x<W;x++){int xx=x+dx,yy=y+dy;if(xx>=0&&yy>=0&&xx<W&&yy<H){size_t i=(size_t)y*W+x,j=(size_t)yy*W+xx;F dd=max(0.f,sum[x]*nn);F fd=0;for(int c=0;c<nf;c++){F d=(Fe[i*nf+c]-Fe[j*nf+c])*fs[c];fd=max(fd,d*d);}F w=expf(-max(dd,fd));if(w>.0005f){F*o=&acc[i*(nc+1)];for(int c=0;c<nc;c++)o[c]+=w*A[j*nc+c];o[nc]+=w;}}}
   for(int x=0;x<W;x++)sum[x]+=w1[min(H-1,y+P+1)*W+x]-w1[max(0,y-P)*W+x];}
 }
 #pragma omp critical
 for(size_t i=0;i<acc.size();i++)out[i]+=acc[i];
 }}
