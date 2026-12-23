// Exact 13-instruction exclusion under the unlimited-value relaxation.
// Uses the independently established minimum first target hit at instruction 7.
// Therefore a <=13-instruction witness must use exactly six helpers before any
// of the seven targets and no additional helpers. This enumerates that prefix.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>
#include <unordered_set>
#include <cmath>
using U=uint64_t;using A=std::array<U,8>;
constexpr U lim=1000000000000000000ULL;
const std::array<U,7> T={1000000007,1000000012,2000000014,1000000000039,1000000000044,(1ULL<<58)-1,(1ULL<<58)+2};
struct Hash{size_t operator()(A const&a)const{U h=0x9e3779b97f4a7c15ULL;for(U x:a) h=(h^(x+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2)));return h;}};
std::unordered_set<A,Hash> seen[6];
U states[6]={},leaves=0,first_hits=0,complete=0,generated=0,pruned=0;bool found=false,cap=false;
constexpr U maxstates=35000000;
bool contains(A const&a,int n,U x){return std::binary_search(a.begin(),a.begin()+n,x);}
bool istarget(U x){return std::binary_search(T.begin(),T.end(),x);}
bool growth(U m,int d){for(int i=0;i<d;i++){if(m>=T[0])return true;m=m*m;}return m>=T[0];}
std::vector<U> next(A const&a,int n){
 std::vector<U> v;v.reserve(n*n*2);
 auto add=[&](U x){if(x&&x<=lim&&!contains(a,n,x)&&!istarget(x))v.push_back(x);};
 for(int i=0;i<n;i++)for(int j=i;j<n;j++){
 U x=a[i],y=a[j];add(x+y);add(y-x);if(x<=lim/y)add(x*y);if(y%x==0)add(y/x);
 }
 std::sort(v.begin(),v.end());v.erase(std::unique(v.begin(),v.end()),v.end());return v;
}
bool direct(std::vector<U> const&a,U t){
 for(U x:a){
  if(t>x&&std::binary_search(a.begin(),a.end(),t-x))return true;
  if(t<=lim-x&&std::binary_search(a.begin(),a.end(),t+x))return true;
  if(t%x==0&&std::binary_search(a.begin(),a.end(),t/x))return true;
  if(x<=lim/t&&std::binary_search(a.begin(),a.end(),t*x))return true;
 }
 return false;
}
bool close(A const&a,U h){
 std::vector<U> K(a.begin(),a.begin()+7);K.insert(std::lower_bound(K.begin(),K.end(),h),h);
 int hits=0;bool change=true;
 while(change&&hits!=127){
  change=false;
  for(int i=0;i<7;i++)if(!(hits>>i&1)&&direct(K,T[i])){
   K.insert(std::lower_bound(K.begin(),K.end(),T[i]),T[i]);hits|=1<<i;change=true;
  }
 }
 if(hits){first_hits++;if(hits==127){complete++;std::cout<<"WITNESS_HELPERS ";for(U x:K)std::cout<<x<<" ";std::cout<<"\n";return true;}}
 return false;
}
void terminal(A const&a){
 leaves++;
 // At depth 5, only the sixth helper h can be used in the first target
 // operation; derive every possible h by inverse operations or self-square.
 // Intersect with the actual next-step set, then exact monotone target closure.
 auto N=next(a,7);std::vector<U> H;H.reserve(200);
 auto add=[&](U x){if(x&&x<=lim&&std::binary_search(N.begin(),N.end(),x))H.push_back(x);};
 for(U t:T){
  if(!(t&1))add(t/2);
  U q=std::sqrt((long double)t);while((q+1)<=t/(q+1))q++;while(q>t/q)q--;if(q*q==t)add(q);
  for(int j=0;j<7;j++){U x=a[j];if(t>x)add(t-x);if(x>t)add(x-t);if(t<=lim-x)add(t+x);if(t%x==0)add(t/x);if(x%t==0)add(x/t);if(x<=lim/t)add(t*x);}
 }
 std::sort(H.begin(),H.end());H.erase(std::unique(H.begin(),H.end()),H.end());
 generated+=H.size();
 for(U h:H)if(close(a,h)){found=true;return;}
}
void dfs(A const&a,int depth){
 if(found||cap)return;
 int n=depth+2;
 if(!growth(a[n-1],7-depth)){pruned++;return;}
 if(!seen[depth].insert(a).second)return;
 states[depth]++;
 if(seen[depth].size()>maxstates){cap=true;return;}
 if(depth==5){terminal(a);return;}
 auto N=next(a,n);
 for(U v:N){
  A b=a;auto it=std::lower_bound(b.begin(),b.begin()+n,v);std::move_backward(it,b.begin()+n,b.begin()+n+1);*it=v;
  dfs(b,depth+1);if(found||cap)return;
 }
}
int main(){
 auto start=std::chrono::steady_clock::now();A a{};a[0]=3;a[1]=5;dfs(a,0);
 std::cout<<"status "<<(found?"HIT":cap?"UNKNOWN_BUDGET":"EXCLUDED")<<"\n";
 std::cout<<"states ";for(U x:states)std::cout<<x<<" ";std::cout<<"\nleaves "<<leaves<<"\nintersection "<<generated<<"\nfirst_hits "<<first_hits<<"\nfull_hits "<<complete<<"\npruned "<<pruned<<"\nseconds "<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<"\n";
}
