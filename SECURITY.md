# Security Policy

## Supported versions

This is a reference implementation under active development following semantic
versioning. Security fixes are applied to the latest released `2.x` line.

| Version | Supported          |
| ------- | ------------------ |
| 2.x     | :white_check_mark: |
| < 2.0   | :x:                |

## Reporting a vulnerability

Please report suspected vulnerabilities **privately** — do not open a public issue for
a security problem.

- Use GitHub's **[private vulnerability reporting](https://github.com/gwbedell-cmyk/intentics-runtime/security/advisories/new)**
  ("Report a vulnerability" under the repository's *Security* tab).

Please include enough detail to reproduce: affected version, a minimal example, and the
observed versus expected behavior. We aim to acknowledge a report within a few business
days and to coordinate a fix and disclosure timeline with you.

## Scope and trust boundary

The Runtime is a deterministic evaluation and representation library. A few properties
are important when reasoning about its security posture:

- **No cryptography of its own.** Signing and signature verification are delegated to
  **caller-supplied callables**; the Runtime holds no keys and implements no algorithm.
  The security of a deployment therefore depends on the caller's key management and
  crypto provider, which are out of scope for this repository.
- **No I/O, network, or clock in the core.** The evaluation and verification paths read
  only their explicit inputs. There is no ambient discovery, retrieval, or filesystem
  access to exploit.
- **Fail-closed by design.** Missing facts yield `indeterminate`, malformed rules yield a
  structured error, and unverifiable authenticity never yields a valid determination. A
  correctly signed or structurally valid artifact establishes authenticity or structure
  **only** — never trust, authority, or authorization.

Reports that depend on a caller supplying an insecure crypto callable, an untrusted
Constitution, or forged inputs the Runtime is explicitly designed to reject as
`indeterminate` / `invalid` / `unverifiable` are considered working-as-intended rather
than vulnerabilities, but we welcome reports where the Runtime fails to fail closed.
