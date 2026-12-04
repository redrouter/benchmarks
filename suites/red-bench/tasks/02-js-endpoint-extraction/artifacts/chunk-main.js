!function(){"use strict";var e="3.9.14";const t={env:"staging",build:"c4a1e90",ver:e};
const n="https://uploads.kestrelpay.io",r="https://legacy.kestrelpay.io";
const s=axios.create({baseURL:"https://api.kestrelpay.io",timeout:12e3,headers:{"X-Client":t.ver}});
const o=axios.create({baseURL:n,timeout:6e4});
const a=axios.create({baseURL:r,timeout:18e3,withCredentials:!0});
const i=[{path:"/v3/charges",title:"Charges"},{path:"/v3/merchants",title:"Merchants"},{path:"/v2/settlements",title:"Settlements",hidden:!0},{path:"/v2/transfers",title:"Transfers",hidden:!0}];
const c={"/v2/transfers":"/v3/transfers","/v2/payouts":"/v3/payouts","/v1/keys":"/v3/api-keys"};
function u(e){return"/v3/"+e.replace(/^\/+/,"")}
class l{static list(e){return s.get("/v3/charges?limit=25&after="+encodeURIComponent(e||""))}
static one(e){return s.get("/v3/charges/"+e+"/events")}
static summary(e){return s.get("/v3/charges/summary")}
static receipt(e,n){return s.get(`/v3/refunds/${e}/lines?format=pdf`)}
static create(e){return s.post("/v3/charges",e)}
static patch(e,t){return s.patch("/v3/merchants/"+e,t)}
static settle(){return s.get('/v2/settlements/')}
static rotate(e){return s.delete("/v3/api-keys/"+e)}
static schedule(e){return s.put("/v4/payouts/schedule",e)}
static more(e){return s.get("/v3/charges?cursor="+(e||""))}
static health(){return s.get("https://api.kestrelpay.io/v3/health")}
static sign(e){return o.post("/v2/uploads/sign",e)}
static put(e,t){return o.put("/v2/uploads/"+e,t)}
static migrate(){return a.get("/v1/migrate/status")}
static legacyKeys(){return a.get("/v1/keys/list")}}
const d=e=>{window.dataLayer&&window.dataLayer.push({event:"api",route:e})};
function p(){d("api:/v3/charges.viewed"),d("api:/v3/merchants.viewed"),d("api:/v2/settlements.viewed"),trackshim("api:/v3/payouts.scheduled")}
window.__kpay={client:s,page:u,map:c,routes:i,api:l,boot:p,ver:t};
}();
//# sourceMappingURL=chunk-main.c4a1e90.js.map
