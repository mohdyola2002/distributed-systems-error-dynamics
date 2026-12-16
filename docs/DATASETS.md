# Dataset and verified preliminary audit
Source: https://www.kaggle.com/datasets/niladriroy0/distributed-system-architecture-stress-and-failure/data
Local file: distributed_system_architecture_stress_dataset.csv (user supplied; not bundled). SHA-256: `5e49baed7ed8110fde29b188b0d8038d13e798731e52239dc0480613b0d59992`.
Audit reproduced from CSV using pandas: 200,000 rows, 21 columns, 0 missing cells, 0 exact duplicate rows.

## Exact schema
- `architecture_type`
- `deployment_type`
- `communication_type`
- `num_services`
- `num_databases`
- `requests_per_second`
- `avg_payload_kb`
- `read_write_ratio`
- `peak_traffic_multiplier`
- `cpu_utilization_percent`
- `memory_utilization_percent`
- `network_latency_ms`
- `packet_loss_percent`
- `avg_latency_ms`
- `p95_latency_ms`
- `error_rate_percent`
- `db_connection_pool_exhausted`
- `retry_storm_detected`
- `circuit_breaker_open`
- `system_state`
- `root_cause`

## Architecture/state counts
```text
system_state       cascading_failure  degraded  healthy  total_outage
architecture_type                                                    
event_driven                     221     20568    19216             0
hybrid                           238     28874    11168             3
microservices                    231     25516    13682             8
monolith                         259      5043    34855             0
serverless                       274     23467    16358            19
```
## Structural ranges and workload
```text
                  num_services            num_databases            requests_per_second                  
                           min median max           min median max                 min   median      max
architecture_type                                                                                       
event_driven                 5   32.0  59             1    1.0   4                7.02  148.690  2319.12
hybrid                       5   32.0  59             1    1.0   4                7.37  148.430  3199.84
microservices                5   32.0  59             1    1.0   4                8.33  147.900  2699.24
monolith                     1    3.0   4             1    1.0   1                6.62  147.460  2690.02
serverless                   5   32.0  59             1    1.0   4               10.55  148.995  3044.72
```
Monolith services 1–4 versus 5–59 for others; no structural overlap. Monolith database count constant at 1. Marginal request ranges overlap but joint support is unverified. Severe events total 1,253 (0.6265%); unhealthy 104,721 (52.3605%).
## Root cause counts by state
```text
system_state                cascading_failure  degraded  healthy  total_outage
root_cause                                                                    
cpu_saturation                             15       429        0            30
database_lock                               0        46        0             0
network_partition                         434       873        1             0
none                                        0    102120    95278             0
service_dependency_failure                774         0        0             0
```
## Label boundary audit
```text
                  avg_latency_ms          p95_latency_ms          error_rate_percent        cpu_utilization_percent        
                             min      max            min      max                min    max                     min     max
system_state                                                                                                               
cascading_failure         165.82  1455.77         215.32  2803.15              15.01  49.22                    0.00  100.00
degraded                   77.96  1540.75         110.33  3120.98               0.00  15.00                    0.00  100.00
healthy                    40.35   249.90          53.12   300.00               0.00   5.00                    0.00   73.73
total_outage              249.87   507.60         370.76   877.34              15.14  19.28                   92.48  100.00
```
Sharp boundaries suggest rule-based generation; not proof. Verify generation scripts, licence, semantics, independence, flag relationships and joint support. Prior discussion reported synthetic origin; not independently verified here. No time or system identifiers in schema. No claim of real production representativeness. Phase 1 must reproduce and expand audit before approval.
