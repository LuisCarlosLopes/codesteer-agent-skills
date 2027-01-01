import test from "node:test";
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { RadarPage, RadarWidget, RadarNav } from "../dist/ui/index.js";

// Substituto exclusivo dos testes desta versão. A aplicação só usa hooks públicos.
test("renderiza página, widget e navegação em uma ponte de UI simulada", t => {
  t.after(() => { delete globalThis.__paperclipPluginBridge__; });
  const items = [1, 2, 3, 4].map(n => ({ id: String(n), code: "A-" + n, priority: "high", title: "Item " + n }));
  let companyId = "A";
  let result = { data: { companyId, more: false, items }, loading: false, error: null, refresh() {} };
  globalThis.__paperclipPluginBridge__ = { sdkUi: {
    useHostNavigation: () => ({ linkProps: p => ({ href: "/ACME" + p }) }),
    useHostContext: () => ({ companyId }),
    usePluginData: key => { assert.equal(key, "blocked"); return result; }
  }};
  const html = C => renderToStaticMarkup(createElement(C));
  assert.match(html(RadarNav), /ACME\/radar-bloqueios/);
  assert.match(html(RadarPage), /ACME\/issues\/A-4/);
  assert.match(html(RadarPage), /type="search"/);
  assert.doesNotMatch(html(RadarWidget), /Item 4/);
  assert.match(html(RadarWidget), /Item 3/);
  companyId = "B";
  assert.doesNotMatch(html(RadarPage), /Item 1/);
  companyId = null;
  assert.match(html(RadarPage), /Selecione uma empresa/);
  companyId = "A";
  result = { ...result, data: null, error: { message: "informação interna" } };
  assert.match(html(RadarPage), /Tentar novamente/);
  assert.doesNotMatch(html(RadarPage), /informação interna/);
});
