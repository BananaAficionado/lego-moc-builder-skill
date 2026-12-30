#include <math.h>
#include <stdlib.h>
// tris: n*9 screen xyz (z bigger = nearer), cols n*3 float
void tris(int n,const float*t,const float*c,const float*al,int W,int H,float*zb,float*img,int trans){
 for(int i=0;i<n;i++){const float*p=t+9*i;
  float x0=p[0],y0=p[1],z0=p[2],x1=p[3],y1=p[4],z1=p[5],x2=p[6],y2=p[7],z2=p[8];
  float d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);if(fabsf(d)<1e-9)continue;
  int a=floorf(fminf(x0,fminf(x1,x2))),b=ceilf(fmaxf(x0,fmaxf(x1,x2))),e=floorf(fminf(y0,fminf(y1,y2))),f=ceilf(fmaxf(y0,fmaxf(y1,y2)));
  if(a<0)a=0;if(e<0)e=0;if(b>W-1)b=W-1;if(f>H-1)f=H-1;
  for(int y=e;y<=f;y++)for(int x=a;x<=b;x++){float px=x+.5f,py=y+.5f;
   float u=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d,v=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d;
   if(u<-1e-5||v<-1e-5||u+v>1+1e-5)continue;float z=z0+u*(z1-z0)+v*(z2-z0);int k=y*W+x;
   if(z>zb[k]){if(trans){float A=al[i];for(int j=0;j<3;j++)img[3*k+j]=img[3*k+j]*(1-A)+c[3*i+j]*A;}else{zb[k]=z;for(int j=0;j<3;j++)img[3*k+j]=c[3*i+j];}}}}
}
void lines(int n,const float*t,const float*c,int W,int H,float*zb,float*img,float bias,float A){
 for(int i=0;i<n;i++){const float*p=t+6*i;float dx=p[3]-p[0],dy=p[4]-p[1],dz=p[5]-p[2];int m=(int)(fmaxf(fabsf(dx),fabsf(dy)))+1;
  for(int s=0;s<=m;s++){float q=(float)s/m;int x=p[0]+dx*q,y=p[1]+dy*q;if(x<0||y<0||x>=W||y>=H)continue;float z=p[2]+dz*q+bias;int k=y*W+x;
   if(z>zb[k])for(int j=0;j<3;j++)img[3*k+j]=img[3*k+j]*(1-A)+c[3*i+j]*A;}}
}
