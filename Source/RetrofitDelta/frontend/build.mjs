import { build } from "esbuild";
import { mkdir, copyFile } from "node:fs/promises";
await mkdir("../web", { recursive: true });
await build({
  entryPoints: ["src/main.tsx"],
  outfile: "../web/app.js",
  bundle: true,
  minify: true,
  legalComments: "eof",
  target: "es2022",
  define: { "process.env.NODE_ENV": '"production"' },
});
await copyFile("src/index.html", "../web/index.html");
await copyFile("src/styles.css", "../web/app.css");
await copyFile(
  "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
  "../web/inter.woff2",
);
for (const [name, dir] of Object.entries({
  inter: "@fontsource-variable/inter",
  react: "react",
  reactDOM: "react-dom",
  scheduler: "scheduler",
  lucide: "lucide-react",
}))
  await copyFile(
    "node_modules/" + dir + "/LICENSE",
    "../web/" + name + "-LICENSE.txt",
  );
await copyFile("src/mark.svg", "../web/mark.svg");
