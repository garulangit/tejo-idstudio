import { readFile } from "node:fs/promises";
import { build } from "esbuild";
import { transformAsync } from "@babel/core";
import linker from "@angular/compiler-cli/linker/babel";
await build({
  entryPoints: ["build/studio.js"],
  bundle: true,
  target: "es2016",
  outfile: "dist/ui.js",
  plugins: [
    {
      name: "angular-linker",
      setup(b) {
        b.onLoad({ filter: /@angular.*\.mjs$/ }, async ({ path }) => {
          const { code } = await transformAsync(await readFile(path, "utf8"), {
            filename: path,
            plugins: [linker],
            configFile: false,
            babelrc: false,
          });
          return { contents: code };
        });
      },
    },
  ],
});
