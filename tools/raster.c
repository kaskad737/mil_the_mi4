/* z-buffer rasteriser: used to bake textures and to draw previews without the game */
#include <math.h>
#include <stddef.h>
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
