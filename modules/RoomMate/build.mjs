import { build } from "esbuild";
const out = "custom_components/roommate/frontend";
await build({ entryPoints: { "roommate-card": "src/card.js", "roommate-3d": "src/view.js", "roommate-hub": "src/hub.js" }, outdir: out, bundle: true, minify: true, format: "esm", target: "es2022", legalComments: "none", banner: { js: "/* RoomMate, MIT. Bundled libraries: THIRD_PARTY_LICENSES.txt */" } });
