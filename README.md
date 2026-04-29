<div align="center">

# Python Automation in GNS3: VLAN, DHCP and SSH

![Lab](https://img.shields.io/badge/Lab-GNS3%20%2B%20Python-0A66C2)
![Level](https://img.shields.io/badge/Level-CCNA-1f6feb)
![Topic](https://img.shields.io/badge/Topic-PYTHON-2ea44f)

</div>

---

## Overview

A script that takes an empty router and an empty switch to a working LAN: VLAN 10, a DHCP pool, a trunk and SSH access.

| Item | Detail |
|---|---|
| **Lab date** | 29 April 2026 |
| **Language** | Python 3 with telnetlib |
| **Router** | R1: subinterface Fa0/0.10, DHCP pool and SSH version 2 |
| **Switch** | IOU1: access port Et0/0 and trunk Et3/3 |
| **Network** | 192.168.10.0/24 |

## Run it

```bash
python Project05.py
```

> 📝 **Note:** The passwords in the script are replaced with CHANGE_ME, so set your own before you run it. `telnetlib` was removed in Python 3.13. No screenshots were captured for this lab.

## Key Takeaways

- All settings sit at the top of the script. The functions never change.
- RSA key generation needs time, so the script waits 30 seconds.
- Never publish real passwords in code. Read them from the environment or ask for them.

## Files

| File | Description |
|---|---|
| `Project05.py` | Automation script |
| `gns3-project.gns3` | GNS3 project file |

*Lab completed on 29 April 2026. Uploaded to GitHub in December 2026.*

---

<div align="center">

**Maaz Khan** · CCNA-Certified Network & NOC Engineer

[Portfolio](https://maazkhan7.github.io) · [More labs](https://github.com/Maazkhan7?tab=repositories)

</div>
