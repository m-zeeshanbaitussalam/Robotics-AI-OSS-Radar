# Robotics-AI-OSS-Radar

<p align="center"><img src="assets/social_preview.png" alt="Robotics-AI-OSS-Radar banner" width="100%" /></p>

[![CI](https://github.com/m-zeeshanbaitussalam/Robotics-AI-OSS-Radar/actions/workflows/ci.yml/badge.svg)](https://github.com/m-zeeshanbaitussalam/Robotics-AI-OSS-Radar/actions/workflows/ci.yml)
[![Daily Update](https://github.com/m-zeeshanbaitussalam/Robotics-AI-OSS-Radar/actions/workflows/daily_radar.yml/badge.svg)](https://github.com/m-zeeshanbaitussalam/Robotics-AI-OSS-Radar/actions/workflows/daily_radar.yml)
[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-GitHub%20Pages-0ea5e9)](https://m-zeeshanbaitussalam.github.io/Robotics-AI-OSS-Radar/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Automated daily open-source ranking & star-velocity radar** focused specifically on **Drones/UAV**, **ROS 2 & Autonomy**, **FOC/BLDC & Real-Time Firmware**, **KiCad/PCB & Open Hardware**, **CAD-as-Code & CNC**, and **Edge-AI / Local LLMs**.

Inspired by `EvanLi/Github-Ranking`, redesigned with **zero dependencies**, **domain-specific hardware/AI tracks**, **historical JSON time-series snapshots**, honest **star-velocity (`Δ★/day`) tracking** (never fabricated on baseline snapshots), and an **interactive dark-mode GitHub Pages dashboard**.

**Live Dashboard:** https://m-zeeshanbaitussalam.github.io/Robotics-AI-OSS-Radar/

## Categories Tracked (`config/categories.json`)
- [Drones, UAV & Flight Stacks](rankings/drones-uav.md)
- [ROS 2 & Autonomous Robotics](rankings/ros2-robotics.md)
- [FOC, BLDC & Real-Time Firmware](rankings/foc-embedded.md)
- [KiCad, PCB & Open Hardware](rankings/eda-pcb.md)
- [CAD-as-Code & CNC](rankings/cad-as-code.md)
- [Edge-AI, Local LLMs & On-Device Vision](rankings/edge-ai-llm.md)

## Quick Start
```bash
# Run unit tests (zero dependencies)
python -m unittest discover -s tests -v

# Fetch live rankings using GITHUB_TOKEN or authenticated `gh` CLI
python scripts/update_radar.py --use-gh
```

## Author & License
Authored by **Muhammad Zeeshan** ([GitHub](https://github.com/m-zeeshanbaitussalam)) · [MIT License](LICENSE)
