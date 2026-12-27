#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
static int S;static void*srv(void*x){char b[200];while(read(S,b,150)>0)write(S,b,150);return 0;}
static int cmp(const void*a,const void*b){double d=*(double*)a-*(double*)b;return d>0?1:d<0?-1:0;}
static void go(const char*n,int c,int s){S=s;pthread_t t;pthread_create(&t,0,srv,0);char b[200]={0};static double v[20000];for(int i=0;i<20000;i++){double a=clock_gettime_nsec_np(CLOCK_UPTIME_RAW);write(c,b,150);read(c,b,150);v[i]=clock_gettime_nsec_np(CLOCK_UPTIME_RAW)-a;}qsort(v,20000,8,cmp);printf("%s p50 %.1f us p90 %.1f\n",n,v[10000]/1e3,v[18000]/1e3);close(c);close(s);}
int main(){int l=socket(AF_INET,SOCK_STREAM,0),o=1;struct sockaddr_in a={.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};bind(l,(void*)&a,sizeof a);listen(l,1);socklen_t z=sizeof a;getsockname(l,(void*)&a,&z);int c=socket(AF_INET,SOCK_STREAM,0);connect(c,(void*)&a,sizeof a);int s=accept(l,0,0);setsockopt(c,6,TCP_NODELAY,&o,4);setsockopt(s,6,TCP_NODELAY,&o,4);go("tcp",c,s);int p[2];socketpair(AF_UNIX,SOCK_STREAM,0,p);go("unix",p[0],p[1]);}
