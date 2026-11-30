# Provenance of scripts/ste_lint.py

`scripts/ste_lint.py` is a vendored, unmodified copy of an upstream linter.

- Upstream URL: https://github.com/danyuchn/asd-ste100-skill
- Upstream commit: a4905d922500dd7530ca8a0eb9e4940494255709
- Upstream path: `scripts/ste-lint.py`
- Local path: `scripts/ste_lint.py` (only the file name differs)

SHA-256: e0235f25fdb4d085b6384f3dfc41fb649dc7020d80127095c905bc2c12c60481

The code is unmodified. An upgrade re-vendors the file from upstream and
updates this notice, including the `SHA-256:` line above, in the same change.
`tests/test_ste_lint_vendored.py` compares the file's digest with that line.

## One-time selftest

On 2026-11-11, `python3 -I scripts/ste_lint.py --selftest` printed
`selftest OK` and exited 0.

## Line endings

`.gitattributes` keeps the LF endings of `scripts/ste_lint.py` on every checkout.

## Licence

Upstream licence (MIT):

```
MIT License

Copyright (c) 2026 Dustin Yuchen Teng

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
