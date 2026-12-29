/* z-buffer rasteriser: used to bake textures and to draw previews without the game */
#include <math.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
/* v: n*3 corners * (x,y,depth); smaller depth wins (depth = 1/z negated for perspective) */
void raster(int n,const float*v,int W,int H,float*zb,int*id,float*b0,float*b1){
 for(int t=0;t<n;t++){const float*a=v+t*9,*b=a+3,*c=a+6;
  float ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if(fabsf(ar)<1e-9f)continue;
  int x0=floorf(fminf(a[0],fminf(b[0],c[0]))),x1=ceilf(fmaxf(a[0],fmaxf(b[0],c[0])));
  int y0=floorf(fminf(a[1],fminf(b[1],c[1]))),y1=ceilf(fmaxf(a[1],fmaxf(b[1],c[1])));
  if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W)x1=W;if(y1>H)y1=H;
  for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){float px=x+.5f,py=y+.5f;
   float w0=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/ar,w1=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/ar,w2=1-w0-w1;
   if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f)continue;
   float z=w0*a[2]+w1*b[2]+w2*c[2];int k=y*W+x;
   if(z<zb[k]){zb[k]=z;id[k]=t;b0[k]=w0;b1[k]=w1;}}}}

/* pixel -> point and normal of the machine. uv: n*3 corners * (x,y) in pixels, V: n*3 corners * (point, normal). Fills only pixels that nobody owns yet (K<0): the first triangle wins */
int texel(int n,const float*uv,const float*V,int W,int H,int ch,int*K,double*P,double*N){int got=0;
 for(int t=0;t<n;t++){const float*a=uv+t*6,*b=a+2,*c=a+4,*p=V+t*18,*q=p+6,*r=p+12;
  float ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if(fabsf(ar)<1e-9f)continue;
  int x0=floorf(fminf(a[0],fminf(b[0],c[0]))),x1=ceilf(fmaxf(a[0],fmaxf(b[0],c[0])));
  int y0=floorf(fminf(a[1],fminf(b[1],c[1]))),y1=ceilf(fmaxf(a[1],fmaxf(b[1],c[1])));
  if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W)x1=W;if(y1>H)y1=H;
  for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){int k=y*W+x; if(K[k]>=0)continue; float px=x+.5f,py=y+.5f;
   float w0=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/ar,w1=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/ar,w2=1-w0-w1;
   if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f)continue;
   float o[6];for(int j=0;j<6;j++)o[j]=w0*p[j]+w1*q[j]+w2*r[j];
   float l=sqrtf(o[3]*o[3]+o[4]*o[4]+o[5]*o[5]);if(l<1e-12f)l=1e-12f;
   for(int j=0;j<3;j++){P[k*3+j]=o[j];N[k*3+j]=o[j+3]/l;} K[k]=ch;got++;}}
 return got;}

/* open sky from one direction d: adds the weights to w and the free share to s. T: nt*3 corners; zb: work space of res*res; tri: work space of nt*9 */
void sky(int np,const double*P,const double*N,int nt,const double*T,const double*c,double R,int res,const double*d,const double*u,const double*v,double gain,double reach,float*tri,float*zb,int*id,float*b0,float*b1,double*w,double*s){
 for(int i=0;i<nt*3;i++){const double*t=T+i*3;double x=t[0]-c[0],y=t[1]-c[1],z=t[2]-c[2];
  tri[i*3]=((x*u[0]+y*u[1]+z*u[2])/R+1)*res/2;tri[i*3+1]=((x*v[0]+y*v[1]+z*v[2])/R+1)*res/2;tri[i*3+2]=-(x*d[0]+y*d[1]+z*d[2]);}
 for(int i=0;i<res*res;i++)zb[i]=1e30f;
 raster(nt,tri,res,res,zb,id,b0,b1);
 for(int i=0;i<np;i++){const double*n=N+i*3,*p=P+i*3;double k=n[0]*d[0]+n[1]*d[1]+n[2]*d[2];if(k<=.05)continue;
  double x=p[0]+n[0]*.025-c[0],y=p[1]+n[1]*.025-c[1],z=p[2]+n[2]*.025-c[2];
  int a=(int)(((x*u[0]+y*u[1]+z*u[2])/R+1)*res/2),b=(int)(((x*v[0]+y*v[1]+z*v[2])/R+1)*res/2);
  a=a<0?0:a>=res?res-1:a;b=b<0?0:b>=res?res-1:b;
  double gap=-(x*d[0]+y*d[1]+z*d[2])-zb[b*res+a],g=k*gain;w[i]+=g;if(gap<.055||(reach>0&&gap>reach))s[i]+=g;}}

/* smooth value noise on a 32^3 lattice */
void noise(int n,const double*P,double f,const float*t,double*o){
 for(int m=0;m<n;m++){double u[3];long i[3];
  for(int j=0;j<3;j++){double q=P[m*3+j]*f+7.3,e=floor(q);i[j]=(long)e;e=q-e;u[j]=e*e*(3-2*e);}
  double r=0;for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int c=0;c<2;c++)
   r+=t[((i[0]+a)&31)*1024+((i[1]+b)&31)*32+((i[2]+c)&31)]*(a?u[0]:1-u[0])*(b?u[1]:1-u[1])*(c?u[2]:1-u[2]);
  o[m]=r;}}

/* first free place (top row first, then left) for the mask m of h*w cells in the occupancy grid. Returns y*W+x or -1.
   rs: for every mask cell the start of its run in the row. An occupied cell under the mask pushes the mask to the right of it at once */
int fit(const unsigned char*occ,int H,int W,const unsigned char*m,const int*rs,int h,int w){
 int ro=0;
 for(int y=0;y+h<=H;y++)for(int x=0;x+w<=W;){int jump=0;
  for(int q=0;q<h&&!jump;q++){int r=(ro+q)%h;const unsigned char*o=occ+(size_t)(y+r)*W+x,*k=m+(size_t)r*w;
   for(int c=w-1;c>=0;c--)if(o[c]&k[c]){jump=c-rs[(size_t)r*w+c]+1;ro=r;break;}}
  if(!jump)return y*W+x; x+=jump;}
 return -1;}

/* maps points through a triangulated chart: o = image of q. org: first corner of every triangle, d: inverse 2*2 matrices, b: 3 image corners. The best triangle has the largest smallest weight */
void warp(int nq,const double*q,int nf,const double*org,const double*d,const double*b,double*o){
 for(int i=0;i<nq;i++){double best=-1e300,x=q[i*2],y=q[i*2+1];int t=0;
  for(int f=0;f<nf;f++){double u=x-org[f*2],v=y-org[f*2+1],w1=d[f*4]*u+d[f*4+1]*v,w2=d[f*4+2]*u+d[f*4+3]*v,w0=1-w1-w2,m=w0<w1?w0:w1;m=m<w2?m:w2;if(m>best){best=m;t=f;}}
  double u=x-org[t*2],v=y-org[t*2+1],w1=d[t*4]*u+d[t*4+1]*v,w2=d[t*4+2]*u+d[t*4+3]*v,w0=1-w1-w2;
  for(int j=0;j<2;j++)o[i*2+j]=w0*b[t*6+j]+w1*b[t*6+2+j]+w2*b[t*6+4+j];}}

/* marks the cells under n segments (x0,y0,x1,y1), k samples each, shifted by z: thin charts miss every pixel centre and would leave no trace */
void edges(int n,const double*e,int k,double z,int W,int H,unsigned char*m){
 double st=1./(k-1);for(int i=0;i<k;i++){double f=i==k-1?1.:i*st;for(int j=0;j<n;j++){const double*s=e+j*4;
  int x=(int)(s[0]*(1-f)+s[2]*f+z),y=(int)(s[1]*(1-f)+s[3]*f+z);x=x<0?0:x>=W?W-1:x;y=y<0?0:y>=H?H-1:y;m[y*W+x]=1;}}}

/* high to low poly: from every point p a ray goes in along -n and meets the front faces of the detail. h - height of the outermost hit above p, o - its smooth normal. No hit, or a hit below the skin: h = 0, o = n, hit = 0. V: nt*3 corners * (point, normal) */
void hits(int np,const double*P,const double*N,int nt,const double*V,double front,double*h,double*o,unsigned char*hit){
 for(int i=0;i<np;i++){const double*p=P+i*3,*n=N+i*3;double best=0;hit[i]=0;h[i]=0;for(int j=0;j<3;j++)o[i*3+j]=n[j];
  for(int t=0;t<nt;t++){const double*a=V+t*18,*b=a+6,*c=a+12;double u[3],v[3],w[3];
   for(int j=0;j<3;j++){u[j]=b[j]-a[j];v[j]=c[j]-a[j];w[j]=p[j]-a[j];}
   double g[3]={u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]},k=g[0]*n[0]+g[1]*n[1]+g[2]*n[2];if(k<=1e-14)continue;
   double q[3]={n[1]*w[2]-n[2]*w[1],n[2]*w[0]-n[0]*w[2],n[0]*w[1]-n[1]*w[0]};
   double s=(v[0]*q[0]+v[1]*q[1]+v[2]*q[2])/k,r=-(u[0]*q[0]+u[1]*q[1]+u[2]*q[2])/k;if(s<-1e-6||r<-1e-6||s+r>1+1e-6)continue;
   double d=-(g[0]*w[0]+g[1]*w[1]+g[2]*w[2])/k;if(d<=best||d>front)continue;
   best=d;hit[i]=1;h[i]=d;for(int j=0;j<3;j++)o[i*3+j]=(1-s-r)*a[3+j]+s*b[3+j]+r*c[3+j];}
  if(hit[i]){double*e=o+i*3,l=sqrt(e[0]*e[0]+e[1]*e[1]+e[2]*e[2]);if(l<1e-12)l=1e-12;for(int j=0;j<3;j++)e[j]/=l;}}}

/* DXT1 and DXT5 colour blocks. p: n blocks * 16 pixels * 3 (0..255); out: n * 8 bytes. Always four colours, never the transparent one.
   Endpoints are fitted by least squares and checked against their neighbours. Nearly flat blocks also start from a mixed entry of the palette:
   565 has more green than red and blue steps, and without it dark greys come out greenish in one block and purple in the next */
static inline float full5(int v){return (float)((v<<3)|(v>>2));}
static inline float full6(int v){return (float)((v<<2)|(v>>4));}
static float assign(const float*p,const int e[2][3],unsigned char*k){
 float c[4][3],s=0;for(int j=0;j<3;j++){c[0][j]=j==1?full6(e[0][j]):full5(e[0][j]);c[1][j]=j==1?full6(e[1][j]):full5(e[1][j]);c[2][j]=(2*c[0][j]+c[1][j])/3;c[3][j]=(c[0][j]+2*c[1][j])/3;}
 for(int i=0;i<16;i++){float b=1e30f;int w=0;for(int q=0;q<4;q++){float x=p[i*3]-c[q][0],y=p[i*3+1]-c[q][1],z=p[i*3+2]-c[q][2],d=x*x+y*y+z*z;if(d<b){b=d;w=q;}}k[i]=w;s+=b;}
 return s;}
static const float W0[4]={1,0,2/3.f,1/3.f};
/* best endpoints of every channel for given palette numbers */
static void solve(const float*p,const unsigned char*k,int e[2][3]){
 float a=0,b=0,c=0;for(int i=0;i<16;i++){float w=W0[k[i]],v=1-w;a+=w*w;b+=w*v;c+=v*v;}
 float det=a*c-b*b;
 for(int j=0;j<3;j++){float x=0,y=0,m=0;for(int i=0;i<16;i++){float w=W0[k[i]],q=p[i*3+j];x+=w*q;y+=(1-w)*q;m+=q;}
  int top=j==1?63:31;float u,v;if(det>1e-3f){u=(x*c-y*b)/det;v=(y*a-x*b)/det;}else u=v=m/16;
  int g=(int)lrintf(u*top/255),h=(int)lrintf(v*top/255);float best=1e30f;int bg=0,bh=0;
  for(int s=g-1;s<=g+1;s++)for(int t=h-1;t<=h+1;t++){int gg=s<0?0:s>top?top:s,hh=t<0?0:t>top?top:t;float f=j==1?full6(gg):full5(gg),l=j==1?full6(hh):full5(hh);
   float err=a*f*f+2*b*f*l+c*l*l-2*(f*x+l*y);if(err<best-1e-4f){best=err;bg=gg;bh=hh;}}
  e[0][j]=bg;e[1][j]=bh;}}
static float refine(const float*p,int e[2][3],unsigned char*k){
 float s=assign(p,e,k);for(int r=0;r<6;r++){int f[2][3];unsigned char q[16];solve(p,k,f);float t=assign(p,f,q);if(t>=s-1e-3f)break;s=t;memcpy(e,f,sizeof(f));memcpy(k,q,16);}
 return s;}
void dxt(int n,const float*P,unsigned char*out){
 for(int b=0;b<n;b++){const float*p=P+b*48;float m[3]={0},C[6]={0};int e[2][3]={{0}},f[2][3];unsigned char k[16],q[16];
  for(int i=0;i<16;i++)for(int j=0;j<3;j++)m[j]+=p[i*3+j]/16;
  for(int i=0;i<16;i++){float x=p[i*3]-m[0],y=p[i*3+1]-m[1],z=p[i*3+2]-m[2];C[0]+=x*x;C[1]+=x*y;C[2]+=x*z;C[3]+=y*y;C[4]+=y*z;C[5]+=z*z;}
  float a[3]={1,1,1};for(int r=0;r<6;r++){float x=C[0]*a[0]+C[1]*a[1]+C[2]*a[2],y=C[1]*a[0]+C[3]*a[1]+C[4]*a[2],z=C[2]*a[0]+C[4]*a[1]+C[5]*a[2],l=fmaxf(fabsf(x),fmaxf(fabsf(y),fabsf(z)));if(l<1e-6f)break;a[0]=x/l;a[1]=y/l;a[2]=z/l;}
  float l=sqrtf(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]),lo=1e30f,hi=-1e30f;for(int j=0;j<3;j++)a[j]/=l;
  for(int i=0;i<16;i++){float t=(p[i*3]-m[0])*a[0]+(p[i*3+1]-m[1])*a[1]+(p[i*3+2]-m[2])*a[2];lo=fminf(lo,t);hi=fmaxf(hi,t);}
  float best=1e30f;
  for(int v=0;v<2;v++){float in=v?(hi-lo)/16:0;for(int j=0;j<3;j++){int top=j==1?63:31;float x=(m[j]+a[j]*(hi-in))*top/255,y=(m[j]+a[j]*(lo+in))*top/255;f[0][j]=(int)lrintf(x<0?0:x>top?top:x);f[1][j]=(int)lrintf(y<0?0:y>top?top:y);}
   float s=refine(p,f,q);if(s<best){best=s;memcpy(e,f,sizeof(f));memcpy(k,q,16);}}
  if(hi-lo<24)for(int v=2;v<4;v++){for(int i=0;i<3;i++){int top=i==1?63:31;float er=1e30f;for(int g=0;g<=top;g++)for(int h=g-3<0?0:g-3;h<=g+3&&h<=top;h++){float x=i==1?full6(g):full5(g),y=i==1?full6(h):full5(h),d=fabsf(W0[v]*x+(1-W0[v])*y-m[i])+abs(g-h)*.02f;if(d<er){er=d;f[0][i]=g;f[1][i]=h;}}}
   float s=refine(p,f,q);if(s<best){best=s;memcpy(e,f,sizeof(f));memcpy(k,q,16);}}
  unsigned c0=(e[0][0]<<11)|(e[0][1]<<5)|e[0][2],c1=(e[1][0]<<11)|(e[1][1]<<5)|e[1][2],w=0;
  if(c0<c1){unsigned t=c0;c0=c1;c1=t;for(int i=0;i<16;i++)k[i]^=1;}
  if(c0==c1)memset(k,0,16);
  for(int i=0;i<16;i++)w|=(unsigned)k[i]<<(2*i);
  unsigned char*o=out+b*8;o[0]=c0;o[1]=c0>>8;o[2]=c1;o[3]=c1>>8;o[4]=w;o[5]=w>>8;o[6]=w>>16;o[7]=w>>24;}}

/* connected areas of pixels with on = 1 inside one chart: L gets the number of the first pixel of the area, -1 elsewhere */
static int root(int*L,int i){while(L[i]!=i){L[i]=L[L[i]];i=L[i];}return i;}
void areas(int H,int W,const unsigned char*on,const int*K,int*L){
 for(int i=0;i<H*W;i++)L[i]=on[i]?i:-1;
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){int i=y*W+x;if(!on[i])continue;
  if(x&&on[i-1]&&K[i-1]==K[i]){int a=root(L,i),b=root(L,i-1);if(a<b)L[b]=a;else L[a]=b;}
  if(y&&on[i-W]&&K[i-W]==K[i]){int a=root(L,i),b=root(L,i-W);if(a<b)L[b]=a;else L[a]=b;}}
 for(int i=0;i<H*W;i++)if(on[i])L[i]=root(L,i);}

/* contact shade: how much of the sky above the points is covered by the triangles of a part closer than reach, nearer - darker. o: 0..1. D: nd unit vectors all around */
void touch(int np,const double*P,const double*N,int nt,const double*T,int nd,const double*D,double reach,double*o){
 double*B=malloc(nt*6*sizeof(double));int*L=malloc(nt*sizeof(int));
 for(int t=0;t<nt;t++)for(int j=0;j<3;j++){const double*a=T+t*9;double x=a[j],y=a[3+j],z=a[6+j];B[t*6+j]=fmin(x,fmin(y,z))-reach;B[t*6+3+j]=fmax(x,fmax(y,z))+reach;}
 for(int i=0;i<np;i++){const double*n=N+i*3;double p[3];int c=0;for(int j=0;j<3;j++)p[j]=P[i*3+j]+n[j]*.0015;o[i]=0;
  for(int t=0;t<nt;t++){const double*b=B+t*6;if(p[0]>b[0]&&p[0]<b[3]&&p[1]>b[1]&&p[1]<b[4]&&p[2]>b[2]&&p[2]<b[5])L[c++]=t;}
  if(!c)continue;
  double w=0,s=0;
  for(int q=0;q<nd;q++){const double*d=D+q*3;double k=d[0]*n[0]+d[1]*n[1]+d[2]*n[2];if(k<=.03)continue;w+=k;double best=reach;
   for(int m=0;m<c;m++){const double*a=T+L[m]*9;double u[3],v[3],r[3];for(int j=0;j<3;j++){u[j]=a[3+j]-a[j];v[j]=a[6+j]-a[j];r[j]=p[j]-a[j];}
    double h[3]={d[1]*v[2]-d[2]*v[1],d[2]*v[0]-d[0]*v[2],d[0]*v[1]-d[1]*v[0]},e=u[0]*h[0]+u[1]*h[1]+u[2]*h[2];if(fabs(e)<1e-14)continue;
    double x=(r[0]*h[0]+r[1]*h[1]+r[2]*h[2])/e;if(x<0||x>1)continue;double g[3]={r[1]*u[2]-r[2]*u[1],r[2]*u[0]-r[0]*u[2],r[0]*u[1]-r[1]*u[0]},y=(d[0]*g[0]+d[1]*g[1]+d[2]*g[2])/e;if(y<0||x+y>1)continue;
    double t=(v[0]*g[0]+v[1]*g[1]+v[2]*g[2])/e;if(t>0&&t<best)best=t;}
   s+=k*(1-best/reach);}
  o[i]=w>0?s/w:0;}
 free(B);free(L);}

/* can any of the points of one face be seen from outside? A direction is closed if a triangle turned to the viewer stands in it: back faces are not drawn.
   Q: 12 numbers per triangle - corner, two edges, normal; B: centre and radius. The triangle that closed a direction for one point is tried first for the next one. */
int seen(int np,const double*P,const double*n,int nt,const double*Q,const double*B,int nd,const double*D){
 static const double far_[4]={.06,.25,.9,1e9};int*L=malloc(nt*sizeof(int)),*C=malloc(nd*sizeof(int)),m=0,got=0,last=-1;double c[3]={0,0,0};float*R=malloc(nt*sizeof(float));
 for(int i=0;i<np;i++)for(int j=0;j<3;j++)c[j]+=P[i*3+j]/np;
 for(int t=0;t<nt;t++){const double*b=B+t*4;double x=b[0]-c[0],y=b[1]-c[1],z=b[2]-c[2];R[t]=(float)(sqrt(x*x+y*y+z*z)-b[3]);}
 for(int q=0;q<4;q++)for(int t=0;t<nt;t++)if(R[t]<far_[q]&&(!q||R[t]>=far_[q-1]))L[m++]=t;
 for(int k=0;k<nd;k++)C[k]=-1;
 for(int i=0;i<np&&!got;i++)for(int k=0;k<nd&&!got;k++){const double*d=D+k*3,*p=P+i*3;if(d[0]*n[0]+d[1]*n[1]+d[2]*n[2]<=.03)continue;int hit=0;
  for(int s=-2;s<m;s++){int t=s==-2?C[k]:s==-1?last:L[s];if(t<0)continue;const double*a=Q+t*12;double w=d[0]*a[9]+d[1]*a[10]+d[2]*a[11];if(w<=0)continue;
   double r[3]={p[0]-a[0],p[1]-a[1],p[2]-a[2]},l=-(r[0]*a[9]+r[1]*a[10]+r[2]*a[11]);if(l<=1e-4*w)continue;
   double h[3]={d[1]*r[2]-d[2]*r[1],d[2]*r[0]-d[0]*r[2],d[0]*r[1]-d[1]*r[0]},u=a[6]*h[0]+a[7]*h[1]+a[8]*h[2];if(u<0||u>w)continue;double v=-(a[3]*h[0]+a[4]*h[1]+a[5]*h[2]);if(v<0||u+v>w)continue;
   hit=1;C[k]=last=t;break;}
  if(!hit)got=1;}
 free(L);free(C);free(R);return got;}
