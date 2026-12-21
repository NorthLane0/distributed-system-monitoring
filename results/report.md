# Experiment Report

## Objective

Evaluate a three-node local monitoring prototype using real and simulated process metrics.

## Test setup

- Node A:
- Node B:
- Node C:
- Test date/time:
- Streamlit polling interval: 2 seconds
- HTTP timeout: 0.75 seconds

## A. Normal operation

- Duration:
- Successful requests:
- Failed requests:
- Success rate:
- Average HTTP response time:
- P50/P95 HTTP response time:
- Observations:

## B. Artificial overload

- Simulated node:
- Artificial mode confirmed:
- Start time:
- Time to first WARNING:
- Highest observed CPU:
- Observations:

## C. Failure and recovery

Record three runs from the timestamp of stopping the process until the dashboard reports OFFLINE and then reports ONLINE again.

| Run | Stop time | OFFLINE detected | Detection delay | Restart time | ONLINE detected | Recovery delay |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

## Comparison

Expected behavior and actual behavior:

- Lost node did not affect polling of the other nodes:
- WARNING appeared above 80 percent:
- OFFLINE appeared after two consecutive failed polls:
- Successful response restored node status:

## Limitations

The dashboard holds only 60 in-memory measurements per node, so closing or refreshing the dashboard can discard history. The dashboard is a central point of failure, polling is pull-based, and psutil CPU values describe the node process rather than host-wide utilization. The overload test is artificial and must not be reported as real workload.
