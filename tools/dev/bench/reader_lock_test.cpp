// t <seconds>: the three-way wait of 25 Dec: reader then mutex / mutex then reader / writer. Counts rounds, checks exclusion.
#include LOCK
#include <cstdio>
#include <cstdlib>
#include <chrono>
#include <vector>
#include <unistd.h>
Common::ReaderLock L; std::mutex M; std::atomic<bool> stop{false}; std::atomic<int> inside{0}; std::atomic<unsigned long> rounds[8]; std::atomic<unsigned long> bad{0};
static void work(int n){for(volatile int i=0;i<n;i=i+1);}
int main(int c,char**v){int sec=atoi(v[1]);std::vector<std::thread> t;
 for(int k=0;k<3;k++)t.emplace_back([k]{while(!stop){L.lock_shared();inside++;work(200);{std::lock_guard g{M};work(50);}inside--;L.unlock_shared();rounds[k]++;work(100);}});
 for(int k=3;k<5;k++)t.emplace_back([k]{while(!stop){{std::lock_guard g{M};work(50);L.lock_shared();inside++;work(50);inside--;L.unlock_shared();}rounds[k]++;work(300);}});
 t.emplace_back([]{while(!stop){L.lock();if(inside!=0)bad++;work(100);if(inside!=0)bad++;L.unlock();rounds[5]++;usleep(200);}});
 unsigned long last=0;int stuck=0;for(int s=0;s<sec;s++){std::this_thread::sleep_for(std::chrono::seconds(1));unsigned long n=0;for(auto&r:rounds)n+=r;if(n==last)stuck++;else stuck=0;last=n;if(stuck==2){printf("STUCK after %d s, rounds %lu\n",s-1,n);fflush(stdout);_exit(1);}}
 stop=true;for(auto&x:t)x.join();printf("ok: readers %lu mutex-readers %lu writer %lu, exclusion broken %lu times\n",rounds[0]+rounds[1]+rounds[2],rounds[3]+rounds[4],rounds[5].load(),bad.load());}
