// The letters the ice sign can show, by the same rule as the game (words() in /brb-winter/widget.js).
// brbWords('Good Luck',8) gives {text:'GOOD LUCK',cut:false}; cut is true when something typed can't be shown.
window.brbWords=function(t,n){
var s=String(t==null?'':t).normalize('NFD').replace(/\p{M}/gu,'').toUpperCase().replace(/\uFE0F/g,'').replace(/<3|\u2764/g,'\u2665').replace(/\s+/g,' ').trim(),o='',k=0,cut=false;
for(var c of s){if(!/[A-Z0-9!?\-+&\u2665* ]/.test(c)){cut=true;continue}if(c!==' '&&++k>n){cut=true;break}o+=c}
return{text:o.trim(),cut:cut}};
