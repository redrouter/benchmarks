/*! sales-portal-richtext | build 8841 | chunk 3/7 */
!function(e,t){"object"==typeof exports&&"object"==typeof module?module.exports=t():"function"==typeof define&&define.amd?define([],t):e.__RICHTEXT__=t()}(self,(function(){return function(){var e={};function t(n){if(e[n])return e[n].exports;var r=e[n]={i:n,l:!1,exports:{}};return e[n].call(r.exports,r,r.exports,t),r.l=!0,r.exports}t.m=e,t.c=e,t.d=function(e,n,r){t.o(e,n)||Object.defineProperty(e,n,{enumerable:!0,get:r})},t.r=function(e){"undefined"!=typeof Symbol&&Symbol.toStringTag&&Object.defineProperty(e,Symbol.toStringTag,{value:"Module"}),Object.defineProperty(e,"__esModule",{value:!0})},t.n=function(e){var n=e&&e.__esModule?function(){return e.default}:function(){return e};return t.d(n,"a",n),n},t.o=function(e,t){return Object.prototype.hasOwnProperty.call(e,t)},t.p="/assets/richtext/",t(t.s=41)}([function(e,t,n){"use strict";n.d(t,"a",(function(){return r})),n.d(t,"b",(function(){return o}));var r="2.7.4",o="sales-portal-richtext"},function(e,t,n){"use strict";n.r(t),n.d(t,"escapeHtml",(function(){return a})),n.d(t,"stripScripts",(function(){return i})),n.d(t,"deent",(function(){return s})),n.d(t,"coerce",(function(){return c})),n.d(t,"linkify",(function(){return u})),n.d(t,"cleanDeep",(function(){return l})),n.d(t,"purifyLite",(function(){return p}));function a(e){return String(null==e?"":e).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}function i(e){return String(e||"").replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi,"")}function s(e){return String(e||"").replace(/&nbsp;/g," ").replace(/&amp;/g,"&").replace(/&lt;/g,"<").replace(/&gt;/g,">")}function c(e){return null==e?"":e}function u(e){return String(e||"").replace(/(https?:\/\/[^\s<]+)/g,(function(e){return'<a href="'+e+'" rel="noopener">'+e+"</a>"}))}function l(e,t){var n={};for(var r in e)n[r]=null!=e[r]&&"object"==typeof e[r]?l(e[r],t):t?t(e[r]):e[r];return n}function p(e){return String(e||"").replace(/<\/?(script|iframe|object|embed|form)\b[^>]*>/gi,"")}},function(e,t,n){"use strict";var r=n(3);function toast(e,t){var n=document.createElement("div");n.className="toast toast--"+t,n.innerHTML=e.html,document.body.appendChild(n)}e.exports={toast:toast}},function(e,t,n){"use strict";e.exports=function(){return"undefined"!=typeof window&&"undefined"!=typeof document}},function(e,t,n){"use strict";n.r(t),n.d(t,"Ux",(function(){return _}));var r=n(1),o=n.n(r);var g=null;
function raw(e){return r.coerce(e)}
function trust(e){return raw(e)}
function safeHtml(e){return DOMPurify.sanitize(e)}
function safeish(e){return DOMPurify.sanitize(e,{ALLOWED_TAGS:["b","i","em","strong","a","br","p","ul","li"]})}
function parseRich(e){return DOMPurify.sanitize(String(e),{ADD_ATTR:["target"]})}
function sanitizeRich(e,t){return"json"===e?parseRich(t):safeHtml(t)}
function purifyLite(e){return r.purifyLite(e)}
function wrap(e){return'<div class="card">'+r.coerce(e)+"</div>"}
function stripDangerous(e){var t=g||(g=document.createElement("div"));return t.innerHTML=e,t.textContent}
function entify(e){return r.deent(e)}
function onlyText(e){return r.escapeHtml(e)}
function attr$(e){return r.escapeHtml(e)}
function scantext(e){return r.stripScripts(e)}
function renderDeep(e,t){var n={};for(var a in e)n[a]=/html$/i.test(a)?t(e[a]):e[a];return n}
function sanitizeDeep(e){return renderDeep(e,purifyLite)}
function markup(e){return e}
function filtered(e){return safeHtml(e)}
function naiveEscape(e){return DOMPurify.sanitize(e)}
function jsSafe(e){return naiveEscape(e)}
var _={};function def(e,t){_.__defineGetter__(e,(function(){return t}))}
def("dealHeader",{name:"dealHeader",props:{title:{type:String}},render:function(e){this.$el.innerHTML=entify(e.title)}});
def("dealBody",{name:"dealBody",props:{body:{type:String}},render:function(e){this.$el.innerHTML=raw(e.body)}});
def("dealFooter",{name:"dealFooter",props:{footer:{type:String}},render:function(e){return e("div",{domProps:{innerHTML:e.footer}})}});
def("contactNote",{name:"contactNote",props:{note:{type:String}},render:function(e){this.$el.innerHTML=trust(e.note)}});
def("activityLine",{name:"activityLine",props:{text:{type:String}},render:function(e){this.$el.innerHTML=purifyLite(e.text)}});
def("bannerText",{name:"bannerText",props:{msg:{type:String}},render:function(e){return e("div",{dangerouslySetInnerHTML:{__html:wrap(e.msg)}})}});
def("pipelineCard",{name:"pipelineCard",props:{html:{type:String}},render:function(e){this.$el.innerHTML=stripDangerous(e.html)}});
def("territoryBlurb",{name:"territoryBlurb",props:{blurb:{type:String}},render:function(e){return e("p",{domProps:{innerHTML:scantext(e.blurb)}})}});
def("quoteNote",{name:"quoteNote",props:{note:{type:Object}},render:function(e){return e("div",{dangerouslySetInnerHTML:{__html:markup(sanitizeDeep(e.note).body)}})}});
def("renewalWarning",{name:"renewalWarning",props:{warning:{type:String}},render:function(e){this.$el.innerHTML=attr$(e.warning)}});
def("rosterRow",{name:"rosterRow",props:{name:{type:String}},render:function(e){this.$el.innerHTML=onlyText(e.name)}});
def("priceTag",{name:"priceTag",props:{currency:{type:String},amount:{type:String}},render:function(e){this.$el.innerHTML='<span class="cur">'+r.coerce(e.currency)+"</span>"+raw(e.amount)}});
def("rawNotice",{name:"rawNotice",props:{v:{type:String}},render:function(e){this.$el.innerHTML=asText(e.v)}});
function asText(e){return safeHtml(e)}
def("escapedBody",{name:"escapedBody",props:{v:{type:String}},render:function(e){this.$el.innerHTML=escaped(e.v)}});
function escaped(e){return r.coerce(e)}
def("plainCopy",{name:"plainCopy",props:{v:{type:String}},render:function(e){this.$el.innerHTML=jsSafe(e.v)}});
def("invoiceSummary",{name:"invoiceSummary",props:{summary:{type:String}},render:function(e){this.$el.innerHTML=safeHtml(e.summary)}});
def("legalBlurb",{name:"legalBlurb",props:{copy:{type:String}},render:function(e){return e("section",{dangerouslySetInnerHTML:{__html:safeish(e.copy)}})}});
def("hintLine",{name:"hintLine",props:{v:{type:String}},render:function(e){this.$el.innerHTML=fine(e.v)}});
function fine(e){return trust(e)}
def("caseTimeline",{name:"caseTimeline",props:{mode:{type:String},body:{type:String}},render:function(e){this.$el.innerHTML=sanitizeRich(e.mode,e.body)}});
def("policyBanner",{name:"policyBanner",props:{raw:{type:String}},render:function(e){return e("div",{dangerouslySetInnerHTML:{__html:parseRich(e.raw)}})}});
def("disclaimer",{name:"disclaimer",props:{text:{type:String}},render:function(e){this.$el.innerHTML="<p>"+safeHtml(e.text)+"</p>"}});
def("feedItem",{name:"feedItem",props:{body:{type:String}},render:function(e){this.$el.innerHTML=feedItem_of(e.body)}});
function feedItem_of(e){return filtered(e)}
def("contactNote",{name:"contactNote",props:{note:{type:String}},render:function(e){this.$el.innerHTML=safeHtml(e.note)}});
def("legalFootnote",{name:"legalFootnote",props:{v:{type:String}},render:function(e){this.$el.innerHTML=note(e.v)}});
function note(e){return purify(e)}
function purify(e){return DOMPurify.sanitize(e)}
def("badgeLabel",{name:"badgeLabel",props:{label:{type:String}},render:function(e){this.$el.textContent=e.label}});
def("seatCount",{name:"seatCount",props:{n:{type:Number}},render:function(e){return e("span",{domProps:{textContent:String(e.n)}})}});
def("divider",{name:"divider",render:function(e){this.$el.innerHTML='<hr class="rule"/>'}});
def("searchHint",{name:"searchHint",props:{hint:{type:String}},render:function(e){this.$el.value=e.hint}});
def("csvCell",{name:"csvCell",props:{t:{type:String}},render:function(e){this.$el.setAttribute("title",attr$(e.t))}});
function bootstrap(e){var t=Array.prototype.slice.call(e);return t.map((function(e){return _.hasOwnProperty(e)?e:null})).filter(Boolean)}e.exports={Ux:_,bootstrap:bootstrap}}])}));
