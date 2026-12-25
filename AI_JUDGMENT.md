# AI judgment
- **Where AI helped:** Claude profiled the data and wrote the cleaning SQL, question queries, experiment statistics, dashboard and memo draft.
- **Where it was wrong:** the first city mapping missed "bengaluru " and "hyderabad " (trailing spaces). Net GMV showed six cities and the city night margins were off.
- **How it was checked:** the fix adds trim(); the city list is now exactly four, and night store cost totals 16 stores x 56 nights x Rs 2,300.
- **Add your own checks here** (for example, recompute one question by hand) before submitting.
