{
  "schemaVersion": "1.0.0",
  "kind": "agent_map",
  "project": {
    "id": "vision-active-docking",
    "stage": "prototypes",
    "releaseStatus": "unverified-hardware"
  },
  "map": {
    "claudeEntryPoint": "CLAUDE.md",
    "startHere": "docs/HANDOFF.md",
    "developmentRules": "docs/DEVELOPMENT.md",
    "architecture": "docs/ARCHITECTURE.md",
    "raspberryPiTesting": "docs/RPI_TESTING.md",
    "prototypeGates": "docs/PROTOTYPES.md",
    "configuration": "config/docking.yaml",
    "rosInterfaces": "interfaces/",
    "firmware": "firmware/active_docking/active_docking.ino",
    "core": "core/",
    "diagnostics": "tools/",
    "tests": "tests/",
    "ci": ".github/workflows/ci.yml",
    "hardwareDesign": "docs/HARDWARE_DESIGN.md",
    "hardwareTargetConfig": "config/hardware-rpi-pca9685.yaml"
  },
  "targets": {
    "raspberryPiTests": {
      "ssh": "ssh rpi-docking",
      "endpoint": "pi@192.168.2.2",
      "runbook": "docs/RPI_TESTING.md"
    }
  }
}
