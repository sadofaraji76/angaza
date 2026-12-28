function shops3dHTML(m,STORES){
var L=STORES.filter(function(s){return !m||s.market===m}).slice(0,6).map(function(s){return [s.name,s.ini,s.city]});
return '<div class="s3d"><div class="s3r" id="s3r">'+L.map(function(d,i){
return '<div class="s3s" style="transform:rotateY('+i*360/L.length+'deg) translateZ(190px)"><p>'+d[1]+'</p><b>'+d[0]+'</b></div>';
}).join('')+'</div></div>';
}
var c=document.createElement('style');
c.textContent='.s3d{height:250px;overflow:hidden;perspective:900px}'
+'.s3r{position:relative;margin:30px auto;width:170px;height:180px;transform-style:preserve-3d}'
+'.s3s{backface-visibility:hidden;backface-visibility:hidden;position:absolute;inset:0;text-align:center;background:#0b3d2e;color:#fff;border-top:14px solid #ffc21a;border-radius:8px}'
+'.s3s p{font-size:2.5rem}';
document.head.appendChild(c);
var A=0;
(function f(){var r=document.getElementById('s3r');A+=.3;
if(r)r.style.transform='translateZ(-190px) rotateY('+A+'deg)';
requestAnimationFrame(f)})();
