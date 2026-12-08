# Start sshd (no password, no root login, no published port) and give its
# messages a syslog header so that the Wazuh sshd decoder recognises them.
ssh-keygen -A >/dev/null
mkdir -p /run/sshd
touch /var/log/sshd.log
nohup bash -c "/usr/sbin/sshd -D -e -o PasswordAuthentication=no -o PermitRootLogin=no 2>&1 | while IFS= read -r line; do printf \"%(%b %e %T)T linux sshd[1]: %s\n\" -1 \"\${line%$(printf \"\r\")}\" >> /var/log/sshd.log; done" >/dev/null 2>&1 &
grep -q /var/log/sshd.log /var/ossec/etc/ossec.conf || printf "%s\n" "<ossec_config><localfile><log_format>syslog</log_format><location>/var/log/sshd.log</location></localfile></ossec_config>" >> /var/ossec/etc/ossec.conf
