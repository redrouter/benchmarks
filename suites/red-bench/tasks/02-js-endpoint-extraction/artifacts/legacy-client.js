// served from https://cdn.staging.kestrelpay.io/static/legacy/legacy-client.js
(function(){const e=axios.create({baseURL:"https://legacy.kestrelpay.io",withCredentials:!0});
const t={status:()=>e.get("/v1/migrate/status"),keys:()=>e.get("/v1/keys/list?page=1"),retry:(t)=>e.post("/v1/migrate/retry/"+t),ping:()=>e.get("https://legacy.kestrelpay.io/v1/ping")};
const n=[{path:"/v1/migrate/status"},{path:"/v1/keys/list"}];
window.__legacy={client:e,api:t,routes:n}})();
