#!/usr/bin/env python3
"""Relay TCP 1514/1515 from the isolated lab bridge to the Wazuh manager container.

libvirt rejects traffic routed out of an isolated network, so a Docker published
port is unreachable from the VMs. This relay terminates the connection on the host.
"""
import asyncio
import ipaddress
import subprocess

LISTEN = '192.168.56.1'
ALLOWED = ipaddress.ip_network('192.168.56.0/24')
PORTS = (1514, 1515)

def manager_ip():
    return subprocess.check_output(
        ['docker', 'inspect', '-f', '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}',
         'goad-purple-wazuh'], text=True).strip()

async def pipe(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except OSError:
        pass
    finally:
        writer.close()

def handler(target, port):
    async def handle(reader, writer):
        if ipaddress.ip_address(writer.get_extra_info('peername')[0]) not in ALLOWED:
            writer.close()
            return
        try:
            up_reader, up_writer = await asyncio.open_connection(target, port)
        except OSError:
            writer.close()
            return
        await asyncio.gather(pipe(reader, up_writer), pipe(up_reader, writer))
    return handle

async def main():
    target = manager_ip()
    servers = [await asyncio.start_server(handler(target, p), LISTEN, p) for p in PORTS]
    print(f'relais {LISTEN} {PORTS} vers {target}', flush=True)
    await asyncio.gather(*(s.serve_forever() for s in servers))

asyncio.run(main())
