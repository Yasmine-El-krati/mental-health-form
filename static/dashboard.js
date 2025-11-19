const socket = io();

function appendRow(rowObj) {
  const tableBody = document.getElementById("table-body");
  const tr = document.createElement("tr");

  const headers = Array.from(document.querySelectorAll("#submissions-table thead th")).map(th => th.textContent);

  headers.forEach(h => {
    const td = document.createElement("td");
    td.textContent = rowObj[h] || "";
    tr.appendChild(td);
  });

  // insert at top
  if (tableBody.firstChild) tableBody.insertBefore(tr, tableBody.firstChild);
  else tableBody.appendChild(tr);
}

function showAlert(text) {
  const el = document.getElementById("new-alert");
  el.textContent = text;
  setTimeout(() => { el.textContent = "Waiting for new submissions..."; }, 4000);
}

socket.on("connect", () => console.log("Connected to server via Socket.IO"));

socket.on("new_submission", (data) => {
  console.log("New submission:", data);
  appendRow(data);
  const name = data["student + number"] || data.name || "unknown";
  showAlert(`New submission from: ${name}`);
});































