# Marwein 2024 in plain English — goal, approach, gains

**Paper:** Marwein, Sur, Kandar, *Efficient load distribution in heterogeneous vehicular networks using hierarchical controllers*, Computer Networks 254:110805 (2024).

## Goal

Make load distribution and handovers work better in a heterogeneous vehicular network (Internet of Vehicles) by adding **local SDN controllers at the RSU/fog layer** instead of sending every decision to one central controller. The aim is lower delay and better service for moving vehicles, especially vehicles that can reach only a few RSUs.

## Approach

- Three-tier architecture: vehicles/OBUs at the bottom, RSUs with **local SDN controllers (LSDNC)** in the fog tier, and a **main SDN controller (MSDNC)** above them.
- A vehicle checks its current RSU's signal/bandwidth. If it cannot get its minimum bandwidth, the local controller forwards a handover request to the main controller.
- Local controllers build local decision matrices from the vehicle requests. The main controller combines them, builds a priority matrix, and gives priority to vehicles with fewer available RSUs.
- The main controller selects a new RSU for each handover vehicle using channel bandwidth, signal/SINR, direction-of-arrival information, and a **0-1 integer programming** formulation.
- The paper evaluates the idea in MATLAB with 4 RSUs/8 OBUs in the worked example and 50 RSUs/1000 OBUs in the larger simulation. It compares three modes: conventional central SDN (FCFS), central SDN plus priority, and the proposed local-controller hierarchy.
- **Important:** this is not controller switch migration and not DQN/RL. The paper mentions machine learning only as future work.

## What it gained

- **Lower delay:** about `125 ms` less delay than the conventional SDN setup at 200 OBUs; the paper also reports total delay `5.6 ms` at the local controller versus `247.2 ms` at the main controller (ratio about `1:44.1`).
- **High handover success:** handover served ratio around `99.7–99.95%` across modes.
- **High OBU service:** on-board-unit served ratio around `99.86–99.92%`.
- **Same throughput:** the hierarchical/local-controller model matches the previous model's maximum throughput, while reducing delay.
- **Local decisions:** decisions are made at the RSU/fog controller, avoiding the round trip to the main controller for every handover.

## Limits of the claim

The gains are from an analytical/MATLAB model, not an OpenFlow testbed. The paper does not test controller load balancing via switch migration, does not use DQN/LSTM, and does not report Jain fairness. Its proposed ML component is explicitly future work.

## Why our B6 is only an adaptation

Our B6 takes the *spirit* of the paper — local trigger plus global load-aware choice — and applies it to switch-controller migration: act when a controller queue is above capacity, then choose the top-3 RSU move that minimizes the maximum controller load. That is a labeled policy-logic adaptation, not a reproduction of Marwein's RSU-selection/handover algorithm.
