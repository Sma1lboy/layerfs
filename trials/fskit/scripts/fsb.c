// fsb OP DIR N THREADS [SIZE]  -> one line of JSON; times in ms, per-call in us
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
static double now(void){return clock_gettime_nsec_np(CLOCK_UPTIME_RAW)/1e3;}
static const char*op,*dir;static int n,th;static size_t size=4096;
#define DIRS 100
typedef struct{int id;double a,b,c,d;}T;
static void die(const char*w,const char*p){fprintf(stderr,"%s %s: %s\n",w,p,strerror(errno));exit(1);}
static void*run(void*v){T*t=v;char p[1024];char*buf=malloc(size);memset(buf,'x',size);struct stat st;
 for(int i=t->id;i<n;i+=th){snprintf(p,sizeof p,"%s/d%02d/f%05d.js",dir,i%DIRS,i);memcpy(buf,&i,4);double s=now();
  if(!strcmp(op,"create")){int f=open(p,O_CREAT|O_EXCL|O_WRONLY,0644);if(f<0)die("open",p);double x=now();if(write(f,buf,size)!=(ssize_t)size)die("write",p);double y=now();if(close(f))die("close",p);double z=now();t->a+=x-s;t->b+=y-x;t->c+=z-y;}
  else if(!strcmp(op,"create0")){int f=open(p,O_CREAT|O_EXCL|O_WRONLY,0644);if(f<0)die("open",p);double x=now();close(f);t->a+=x-s;t->c+=now()-x;}
  else if(!strcmp(op,"stat")){if(lstat(p,&st))die("stat",p);t->a+=now()-s;}
  else if(!strcmp(op,"miss")){strcat(p,"x");lstat(p,&st);t->a+=now()-s;}
  else if(!strcmp(op,"read")){int f=open(p,O_RDONLY);if(f<0)die("open",p);double x=now();if(read(f,buf,size)!=(ssize_t)size||memcmp(buf,&i,4)){fprintf(stderr,"BAD DATA %s\n",p);exit(1);}double y=now();close(f);t->a+=x-s;t->b+=y-x;t->c+=now()-y;}
  else if(!strcmp(op,"unlink")){if(unlink(p))die("unlink",p);t->a+=now()-s;}
 }free(buf);return 0;}
int main(int c,char**v){op=v[1];dir=v[2];n=atoi(v[3]);th=atoi(v[4]);if(c>5)size=atol(v[5]);char p[1024];double s;
 if(!strncmp(op,"seq",3)){ // N = MiB, 1 MiB calls
  snprintf(p,sizeof p,"%s/big",dir);char*b=malloc(1<<20);memset(b,7,1<<20);s=now();int w=!strcmp(op,"seqwrite");int f=open(p,w?O_CREAT|O_TRUNC|O_WRONLY:O_RDONLY,0644);if(f<0)die("open",p);
  for(int i=0;i<n;i++){ssize_t r;if(w){memcpy(b,&i,4);r=write(f,b,1<<20);}else r=read(f,b,1<<20);if(r!=1<<20)die("io",p);if(!w&&memcmp(b,&i,4)){fprintf(stderr,"BAD DATA\n");return 1;}}
  if(w&&fsync(f))die("fsync",p);close(f);double ms=(now()-s)/1e3;printf("{\"op\":\"%s\",\"ms\":%.1f,\"MiBps\":%.0f}\n",op,ms,n/(ms/1e3));return 0;}
 if(!strncmp(op,"create",6))for(int i=0;i<DIRS;i++){snprintf(p,sizeof p,"%s/d%02d",dir,i);if(mkdir(p,0755)&&errno!=EEXIST)die("mkdir",p);}
 T t[64]={0};pthread_t h[64];s=now();for(int i=0;i<th;i++){t[i].id=i;pthread_create(h+i,0,run,t+i);}double a=0,b=0,cc=0;for(int i=0;i<th;i++){pthread_join(h[i],0);a+=t[i].a;b+=t[i].b;cc+=t[i].c;}
 double ms=(now()-s)/1e3;printf("{\"op\":\"%s\",\"threads\":%d,\"ms\":%.1f,\"us\":[%.1f,%.1f,%.1f]}\n",op,th,ms,a/n,b/n,cc/n);}
