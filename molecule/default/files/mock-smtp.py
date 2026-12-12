#!/usr/bin/env python3
"""A stand-in for an SMTP relay: STARTTLS on port 2525, TLS on 4650, one login.

Every message it takes is written to /var/log/mock-smtp.log as a line of JSON.
"""
import asyncio
import base64
import json
import ssl

LOGIN = ("alerts", 'pass word#1"x')

context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
context.load_cert_chain("/etc/mock-smtp/cert.pem", "/etc/mock-smtp/key.pem")


async def serve(reader, writer, tls):
    user, sender, recipients = None, None, []

    async def say(line):
        writer.write((line + "\r\n").encode())
        await writer.drain()

    async def hear():
        return (await reader.readline()).decode().rstrip("\r\n")

    def decode(text):
        return base64.b64decode(text).decode()

    await say("220 mock ESMTP")
    while line := await hear():
        verb = line.split(" ")[0].upper()
        if verb == "EHLO":
            offers = ["AUTH PLAIN LOGIN"] if tls else ["STARTTLS"]
            for offer in ["mock"] + offers:
                await say("250-" + offer)
            await say("250 8BITMIME")
        elif verb == "STARTTLS":
            await say("220 go on")
            await writer.start_tls(context)
            tls = True
        elif verb == "AUTH":
            parts = line.split(" ")
            if parts[1].upper() == "PLAIN":
                if len(parts) < 3:
                    await say("334 ")
                    parts.append(await hear())
                _, name, password = decode(parts[2]).split("\0")
            else:
                await say("334 " + base64.b64encode(b"Username:").decode())
                name = decode(await hear())
                await say("334 " + base64.b64encode(b"Password:").decode())
                password = decode(await hear())
            if (name, password) == LOGIN:
                user = name
                await say("235 welcome")
            else:
                await say("535 wrong login")
        elif verb == "MAIL":
            sender, recipients = line.split("<")[1].split(">")[0], []
            await say("250 ok")
        elif verb == "RCPT":
            recipients.append(line.split("<")[1].split(">")[0])
            await say("250 ok")
        elif verb == "DATA":
            await say("354 send it")
            data = []
            while (text := await hear()) != ".":
                data.append(text)
            with open("/var/log/mock-smtp.log", "a") as log:
                log.write(json.dumps({"tls": tls, "user": user, "from": sender,
                                      "to": recipients, "data": "\n".join(data)}) + "\n")
            await say("250 taken")
        elif verb == "QUIT":
            await say("221 bye")
            break
        else:
            await say("250 ok")
    writer.close()


async def main():
    plain = await asyncio.start_server(lambda r, w: serve(r, w, False), "localhost", 2525)
    implicit = await asyncio.start_server(lambda r, w: serve(r, w, True), "localhost", 4650, ssl=context)
    await asyncio.gather(plain.serve_forever(), implicit.serve_forever())


asyncio.run(main())
