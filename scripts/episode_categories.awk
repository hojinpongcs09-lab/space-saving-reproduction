# Query-level recall of burst/switching split by whether Periodic-Reset could
# see the injected hot flows that are in the recent window.
#   aligned                            : t mod W == 0 (Periodic covers the full W)
#   nonaligned_hotflow_before_reset    : an episode overlaps [t-W, cov_start), the
#                                        part of the window Periodic-Reset has reset away
#   nonaligned_no_hotflow_before_reset : otherwise
# Usage (from project root, RUN = official run dir):
#   zcat $RUN/challenging/queries_M*.csv.gz > /tmp/q.csv
#   awk -F, -f scripts/episode_categories.awk $RUN/challenging/episodes_M*.csv /tmp/q.csv \
#     | sort -t, -k1,1 -k2,2n -k3,3 -k4,4
# Output columns: scenario,total_counters,category,method_label,n_seed_alpha,
#   n_queries,tie_recall_mean_pct,tie_recall_sd_pct (SD over the 3x3 seed-alpha run means)
# Every input file's first line is a header and is skipped.
FNR==1 { next }
FILENAME ~ /episodes_/ {
  if ($1!="burst" && $1!="switching") next
  k=$1 SUBSEP ($2+0) SUBSEP $3 SUBSEP ("s" $4) SUBSEP $5 SUBSEP $6 SUBSEP $7; n=++ne[k]; es[k,n]=$8; ee[k,n]=$9; next }
{
  if ($1!="burst" && $1!="switching") next
  W=$5; t=$10; rem=t%W; cov=t-(rem?rem:W); ws=t-W
  k=$1 SUBSEP ($2+0) SUBSEP $3 SUBSEP ("s" $4) SUBSEP $5 SUBSEP $6 SUBSEP $7
  if (rem==0) cat="aligned"
  else { miss=0; for(i=1;i<=ne[k];i++) if (ee[k,i]>ws && es[k,i]<cov) {miss=1;break}
         cat= miss ? "nonaligned_hotflow_before_reset" : "nonaligned_no_hotflow_before_reset" }
  m=$8; b=$9; lab=(m ~ /Cumulative/)?"Cumulative":(m ~ /Periodic/)?"Periodic-Reset":(m ~ /Naive/)?"Naive B=" b:"Bound-Aware B=" b
  g=$1 SUBSEP $6 SUBSEP cat SUBSEP lab; r=g SUBSEP ($2+0) SUBSEP $3
  rs[r]+=$14; rn[r]++; runs[r]=g
}
END {
  for (r in rs) { g=runs[r]; v=rs[r]/rn[r]; c[g]++; s[g]+=v; ss[g]+=v*v; q[g]+=rn[r] }
  for (g in c) { split(g,p,SUBSEP); mu=s[g]/c[g]; sd=(c[g]>1)?sqrt((ss[g]-c[g]*mu*mu)/(c[g]-1)):0; if(sd!=sd) sd=0
    printf "%s,%s,%s,%s,%d,%d,%.4f,%.4f\n", p[1],p[2],p[3],p[4],c[g],q[g],mu*100,sd*100 }
}
