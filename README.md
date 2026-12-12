# lwojcik.msmtp

[![CircleCI](https://dl.circleci.com/status-badge/img/circleci/V1dwBRtheV4cbV1fcyMadH/SwtGprbZqrHWVZP4jMofPV/tree/main.svg?style=shield)](https://dl.circleci.com/status-badge/redirect/circleci/V1dwBRtheV4cbV1fcyMadH/SwtGprbZqrHWVZP4jMofPV/tree/main)

Sends a Debian server's mail through an SMTP relay with [msmtp](https://marlam.de/msmtp/). The `sendmail` and `mail` commands work afterwards, so cron, unattended-upgrades and your scripts can send mail. The server does not receive mail.

Supported and tested: Debian 13 (trixie), ansible-core 2.21 or newer.

## Install

In `requirements.yml`:

```yaml
roles:
  - name: lwojcik.msmtp
    version: v0.1.0
```

Then `ansible-galaxy install -r requirements.yml`.

## Use

Run it with `become: true`. This sends through [Brevo](https://www.brevo.com); the login and the SMTP key are on its "SMTP & API" page.

```yaml
- hosts: servers
  become: true
  tasks:
    - ansible.builtin.include_role:
        name: lwojcik.msmtp
      vars:
        msmtp_host: smtp-relay.brevo.com
        msmtp_user: "{{ vault_smtp_user }}"
        msmtp_password: "{{ vault_smtp_key }}"
        msmtp_from: server@example.com
        msmtp_aliases:
          root: me@example.com
          default: me@example.com
        msmtp_test_to: me@example.com
```

A provider that uses port 465 needs `msmtp_port: 465` and `msmtp_tls: tls`.

## Variables

| Variable               | Default                              | What it does                                                                                                                               |
| ---------------------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `msmtp_enabled`        | `true`                               | Set to `false` for servers that should not send mail. The role then does nothing on them.                                                  |
| `msmtp_host`           |                                      | Required. The SMTP server that sends the mail on.                                                                                          |
| `msmtp_port`           | `587`                                | Its port.                                                                                                                                  |
| `msmtp_tls`            | `starttls`                           | `starttls` upgrades the connection (port 587), `tls` is encrypted from the start (port 465), `off` sends in the clear and allows no login. |
| `msmtp_user`           | `""`                                 | User of the login. Empty sends without one, for a relay that trusts your server.                                                           |
| `msmtp_password`       | `""`                                 | Password of the login, often an API or SMTP key. It is kept in a file only root can read.                                                  |
| `msmtp_group`          | `""`                                 | A group whose members may send mail too. They can then also read the password. The role creates the group, but adds nobody to it.          |
| `msmtp_from`           |                                      | Required. The sender address. Many providers only accept addresses you have verified with them.                                            |
| `msmtp_aliases`        | `{}`                                 | Where mail for local names such as `root` goes, written to `/etc/aliases`. `default` catches the rest. Empty leaves the file alone.        |
| `msmtp_sendmail`       | `true`                               | Installs `msmtp-mta`, which makes msmtp the system's `sendmail`.                                                                           |
| `msmtp_mailx`          | `true`                               | Installs `bsd-mailx` for the `mail` command. It needs `msmtp_sendmail`.                                                                    |
| `msmtp_tls_trust_file` | `/etc/ssl/certs/ca-certificates.crt` | Certificates the server's certificate is checked against. Change it for a relay with a private certificate.                                |
| `msmtp_log`            | `syslog`                             | `syslog` (see `journalctl -t msmtp`), the path of a log file, or `""` for no log.                                                          |
| `msmtp_test_to`        | `""`                                 | Sends a test mail here when the settings change, and fails if it cannot be sent. A failed test is tried again on the next run.             |

## How it works

The role writes `/etc/msmtprc`, readable by root only, so only root can send mail: cron jobs and services that run as root work, those of ordinary users fail with a permission error.

Debian's msmtp cannot let users send without letting them read the password. `msmtp_group` does both, so name a group only for users you trust with it. Where you can, give an application its own SMTP key instead, which you can revoke on its own.

`msmtp` hands each message straight to the relay and keeps no queue. A message that cannot be sent is lost, and the log says why.

## License

MIT
