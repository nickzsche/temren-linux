#!/bin/bash
# Sanal makinenin ICINDE calisir: araclarin varligini ve gercekten acildigini denetler
ok=0; bad=(); run(){ local n=$1; shift; out=$(timeout 50 "$@" 2>&1 </dev/null); rc=$?; if [ $rc -eq 124 ] || [ $rc -ge 126 ] || echo "$out" | grep -qE 'ModuleNotFoundError|ImportError|error while loading shared|LoadError|NoClassDefFound|SyntaxError'; then echo "BOZUK $n rc=$rc $(echo "$out" | grep -E 'Error|error|not found' | tail -1 | cut -c1-140)"; else echo "OK $n"; fi; }
export -f run; export HOME=/root TERM=xterm LC_ALL=C.UTF-8
cat <<'T' | xargs -P 8 -I{} bash -c 'set -f; a="{}"; run ${a%%:*} ${a#*:}'
nmap:nmap --version
masscan:masscan --version
rustscan:rustscan --version
amass:amass -version
subfinder:subfinder -version
theHarvester:theHarvester -h
recon-ng:recon-ng --version
dnsrecon:dnsrecon -h
msfconsole:msfconsole -v
msfvenom:msfvenom --help
searchsploit:searchsploit -h
sqlmap:sqlmap --version
nikto:nikto -Version
gobuster:gobuster --version
ffuf:ffuf -V
feroxbuster:feroxbuster --version
wfuzz:wfuzz --version
wpscan:wpscan --version
nuclei:nuclei -version
dirsearch:dirsearch --version
hydra:hydra -h
john:john --list=build-info
hashcat:hashcat --version
medusa:medusa -V
crunch:crunch
aircrack-ng:aircrack-ng --help
kismet:kismet --version
reaver:reaver -h
wifite:wifite --help
hcxdumptool:hcxdumptool --version
tshark:tshark --version
tcpdump:tcpdump --version
bettercap:bettercap -version
ettercap:ettercap --version
responder:responder --version
netexec:netexec --version
evil-winrm:evil-winrm --version
impacket:impacket-secretsdump -h
bloodhound-python:bloodhound-python -h
certipy:certipy-ad -h
smbclient:smbclient --version
enum4linux-ng:enum4linux-ng -h
sliver:sliver-client version
radare2:radare2 -v
gdb:gdb --version
binwalk:binwalk --help
apktool:apktool --version
jadx:jadx --version
volatility:vol -h
autopsy:which autopsy
sleuthkit:fls -V
foremost:foremost -V
bulk_extractor:bulk_extractor -V
exiftool:exiftool -ver
steghide:steghide --version
stegcracker:stegcracker --version
setoolkit:which setoolkit
burpsuite:which burpsuite
zaproxy:which zaproxy
ghidra:which ghidra
wireshark:wireshark --version
maltego:which maltego
beef:which beef-xss
proxychains:which proxychains4
chisel:chisel --version
trivy:trivy --version
trufflehog:trufflehog --version
impacket-smb:impacket-smbclient -h
T
