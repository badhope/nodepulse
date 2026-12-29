# submorph (vendored)

- Upstream: https://github.com/Juwan-Hwang/submorph · https://www.npmjs.com/package/submorph
- Version: 0.1.2
- License: MIT (see `LICENSE`)
- Purpose: NodePulse uses the offline WebAssembly converter engine for share-link parsing/serialization and sing-box export (no network, no runtime dependencies).

Files:

- `node.js`, `core.js`, `wasm/submorph_wasm.js`, `wasm/submorph_wasm_bg.wasm`: npm package files used by the collector's Node bridge.
- `submorph.browser.js`: 4.7 KB classic-script bundle (esbuild IIFE) exposing `window.Submorph`, used by `site/index.html` on demand.
- `wasm/submorph_wasm_bg.wasm`: also fetched by the browser when the first conversion runs.

Rebuild the browser bundle from the npm package `submorph@0.1.2`:

```bash
cat > entry.js <<'JS'
import { init, convert, version, targets, SubmorphError } from 'submorph';
window.Submorph = { init, convert, version, targets, SubmorphError };
JS
npx esbuild entry.js --bundle --format=iife --minify --outfile=submorph.browser.js
```
