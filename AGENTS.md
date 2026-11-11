{
  "schemaVersion": "1.0.0",
  "kind": "agent_map",
  "project": {
    "id": "vision-active-docking",
    "stage": "prototypes",
    "releaseStatus": "unverified-hardware"
  },
  "map": {
    "architecture": "docs/ARCHITECTURE.md",
    "prototypeGates": "docs/PROTOTYPES.md",
    "configuration": "config/docking.yaml",
    "firmware": "firmware/active_docking/active_docking.ino",
    "core": "core/",
    "tests": "tests/",
    "ci": ".github/workflows/ci.yml",
    "hardwareDesign": "docs/HARDWARE_DESIGN.md",
    "hardwareTargetConfig": "config/hardware-rpi-pca9685.yaml"
  },
  "rules": {
    "commitFormat": "Conventional Commits: type(scope): imperative summary",
    "noAutoArm": true,
    "noUnverifiedHardwareClaims": true,
    "mustRunBeforeCommit": [
      "python -m pytest -q",
      "python -m tools.integration_dry_run"
    ],
    "safety": "Current firmware: legacy Arduino MCU watchdog/STOP; new hardware target: independent fan power cutoff and external watchdog/OE design required (not yet implemented).",
    "priority": "Preserve positively verified objects before rejecting an uncertain object",
    "prototypeOrder": "P0, P1, P2, P3, P4, P5, P6, P7, P8, P9"
  },
  "localOnly": [
    ".venv/",
    "build/",
    "install/",
    "log/",
    ".pytest_cache/",
    "__pycache__/",
    "captures/"
  ]
}
