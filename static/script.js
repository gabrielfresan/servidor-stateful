const byId = id => document.getElementById(id);
let sid = sessionStorage.getItem("sid");
function showSession() {
  byId("open").hidden = Boolean(sid);
  byId("shop").hidden = !sid;
  byId("sid").textContent = sid || "";
}
async function call(url, method = "GET", data) {
  const response = await fetch(url, {
    method, headers: {"Content-Type": "application/json", ...(sid ? {"X-Session-ID": sid} : {})},
    body: data ? JSON.stringify(data) : undefined
  });
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 404) {
      sessionStorage.removeItem("sid");
      sid = null;
      showSession();
    }
    throw new Error(result.erro || "Falha na consulta.");
  }
  sid = result.id;
  sessionStorage.setItem("sid", sid);
  showSession();
  byId("owner").textContent = "Carrinho de " + result.cliente;
  const rows = Object.entries(result.carrinho).map(([product, count]) => {
    const li = document.createElement("li");
    li.textContent = product + " × " + count;
    return li;
  });
  byId("cart").replaceChildren(...rows);
  byId("status").textContent = rows.length ? "Carrinho atualizado." : "Seu carrinho está vazio.";
}
async function action(operation) {
  try { await operation(); }
  catch (error) { byId("status").textContent = error instanceof TypeError ? "Servidor indisponível. Tente consultar novamente." : error.message; }
}
byId("open").onsubmit = event => {
  event.preventDefault();
  action(() => call("/api/sessions", "POST", {cliente: event.target.elements.cliente.value}));
};
byId("items").onsubmit = event => {
  event.preventDefault();
  const fields = event.target.elements;
  action(() => call("/api/cart/items", event.submitter.value, {produto: fields.produto.value, quantidade: Number(fields.quantidade.value)}));
};
byId("refresh").onclick = () => action(() => call("/api/cart"));
showSession();
if (sid) action(() => call("/api/cart"));
