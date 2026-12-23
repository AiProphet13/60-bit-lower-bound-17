// Exact 14-instruction exclusion under the unlimited-value relaxation.
// Uses the independently established minimum first target hit at instruction 7.
// Therefore a <=14-instruction witness must use exactly six helpers before any
// of the seven targets and at most one additional helper. This enumerates that prefix.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>
#include <unordered_set>
#include <cmath>
using U=uint64_t;using A=std::array<U,9>;
constexpr U lim=1000000000000000000ULL;
const std::array<U,7> T={1000000007,1000000012,2000000014,1000000000039,1000000000044,(1ULL<<58)-1,(1ULL<<58)+2};
struct Hash{size_t operator()(A const&a)const{U h=0x9e3779b97f4a7c15ULL;for(U x:a) h=(h^(x+0x9e3779b97f4a7c15ULL+(h<<6)+(h>>2)));return h;}};
std::unordered_set<A,Hash> seen[7];
U states[7]={},leaves=0,first_hits=0,complete=0,generated=0,pruned=0;bool found=false,cap=false;
constexpr U maxstates=12000000;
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

int close_all(std::vector<U>&K){
 int hits=0;bool change=true;
 for(int i=0;i<7;i++)if(std::binary_search(K.begin(),K.end(),T[i]))hits|=1<<i;
 while(change&&hits!=127){
  change=false;
  for(int i=0;i<7;i++)if(!(hits>>i&1)&&direct(K,T[i])){
   K.insert(std::lower_bound(K.begin(),K.end(),T[i]),T[i]);hits|=1<<i;change=true;
  }
 }
 return hits;
}
std::vector<U> next_vec(std::vector<U> const&K){
 std::vector<U> V;
 auto add=[&](U h){if(h&&h<=lim&&!std::binary_search(K.begin(),K.end(),h)&&!istarget(h))V.push_back(h);};
 for(U x:K)for(U y:K)if(x<=y){add(x+y);add(y-x);if(x<=lim/y)add(x*y);if(y%x==0)add(y/x);}
 std::sort(V.begin(),V.end());V.erase(std::unique(V.begin(),V.end()),V.end());return V;
}
void terminal(A const&a){
 leaves++;if(leaves%500000==0)std::cerr<<"terminal states "<<leaves<<" candidates "<<generated<<std::endl;
 // With six helpers present, close all target operations (no extra helpers).
 // One remaining helper h may be introduced before or after any first hit.
 std::vector<U>K(a.begin(),a.begin()+8);
 int hits=close_all(K);
 if(hits)first_hits++;
 if(hits==127){found=true;complete++;return;}
 // For a missing target t that cannot be obtained even if other targets are
 // freely available, the last helper MUST be a direct inverse operand.
 // Intersect these necessary finite sets, then test actual reachability.
 std::vector<U> H;bool initialized=false;

 const int groups[3]={96,24,7}; // high, trillion, billion targets
 for(int mask:groups)if(!(hits&mask)){
  // First hit of a whole target cluster: every target outside cluster is
  // freely available; the whole cluster is absent. This relaxation avoids
  // circular "t1=t2-5, t2=t1+5" claims.
  std::vector<U>A=K;
  for(int j=0;j<7;j++)if(!(mask>>j&1)&&!std::binary_search(A.begin(),A.end(),T[j]))A.insert(std::lower_bound(A.begin(),A.end(),T[j]),T[j]);
  bool free_hit=false;for(int j=0;j<7;j++)if((mask>>j&1)&&direct(A,T[j])){free_hit=true;break;}
  if(free_hit)continue;
  std::vector<U>B;
  auto add=[&](U h){if(h&&h<=lim&&!istarget(h)&&!std::binary_search(K.begin(),K.end(),h))B.push_back(h);};
  for(int j=0;j<7;j++)if(mask>>j&1){
   U t=T[j];if(!(t&1))add(t/2);
   U q=std::sqrt((long double)t);while((q+1)<=t/(q+1))q++;while(q>t/q)q--;if(q*q==t)add(q);
   for(U x:A){if(t>x)add(t-x);if(x>t)add(x-t);if(t<=lim-x)add(t+x);if(t%x==0)add(t/x);if(x%t==0)add(x/t);if(x<=lim/t)add(t*x);}
  }
  std::sort(B.begin(),B.end());B.erase(std::unique(B.begin(),B.end()),B.end());
  if(!initialized){H=B;initialized=true;}
  else{std::vector<U>C;std::set_intersection(H.begin(),H.end(),B.begin(),B.end(),std::back_inserter(C));H=std::move(C);}
  if(H.empty())return;
 }
 if(!initialized)H=next_vec(K);
 generated+=H.size();
 for(U h:H)if(direct(K,h)){
  auto L=K;L.insert(std::lower_bound(L.begin(),L.end(),h),h);
  if(close_all(L)==127){found=true;complete++;std::cout<<"HIT values ";for(U x:L)std::cout<<x<<" ";std::cout<<"\n";return;}
 }
}
void dfs(A const&a,int depth){
 if(found||cap)return;
 int n=depth+2;
 if(!growth(a[n-1],8-depth)){pruned++;return;}
 if(!seen[depth].insert(a).second)return;
 states[depth]++;
 if(seen[depth].size()>maxstates){cap=true;return;}
 if(depth==6){terminal(a);return;}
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
