const fs = require('fs');

function patch(file) {
  if (!fs.existsSync(file)) return;
  let c = fs.readFileSync(file, 'utf8');

  // 1. Weka ID kwenye box ya Muuzaji (Host) na ifiche kwa default
  c = c.replace(
    /<div style="border:2px solid #ff1e2d;border-radius:12px;padding:12px;background:#161923;/,
    '<div id="angazaHostLiveBlock" style="display:none;border:2px solid #ff1e2d;border-radius:12px;padding:12px;background:#161923;'
  );

  // 2. Weka ID kwenye box ya Mteja (Viewer)
  c = c.replace(
    /<div style="border:2px solid #0088ff;border-radius:12px;padding:12px;background:#0e121c;/,
    '<div id="angazaViewerLiveBlock" style="border:2px solid #0088ff;border-radius:12px;padding:12px;background:#0e121c;'
  );

  // 3. Ujumbe kwa mteja asiye na duka + kitufe cha majaribio ya mode
  if (!c.includes('angazaShopNotice')) {
    const notice = `
  <div id="angazaShopNotice" style="display:none;padding:10px;margin-bottom:10px;background:#fff3cd;color:#664d03;border:1px solid #ffecb5;border-radius:8px;font-size:13px">
    🔒 Sehemu ya kurusha Live (Host) ni kwa akaunti ya duka pekee. Tazama Live za maduka hapa chini.
  </div>
  <div style="margin-bottom:10px;font-size:12px">
    <button id="btnToggleShopMode" type="button" style="padding:6px 10px;border:1px solid #066B3A;background:#e8f5e9;color:#066B3A;border-radius:6px;font-weight:700">
      Mode ya majaribio: <span id="shopModeLabel">Mteja</span> (bonyeza kubadili)
    </button>
  </div>
`;
    c = c.replace(
      '<div id="angazaViewerLiveBlock"',
      notice + '\n  <div id="angazaViewerLiveBlock"'
    );
  }

  // 4. Guard script kabla ya </body>
  if (!c.includes('applyAngazaLiveRoleUI')) {
    const guard = `
<script>
(function(){
  function isShopAccount(){
    try{
      if(localStorage.getItem('angaza.role') === 'shop') return true;
      if(localStorage.getItem('angaza.role') === 'customer') return false;
      if(sessionStorage.getItem('angaza.staff')==='1') return true;
      if(sessionStorage.getItem('angaza.key')) return true;
      if(localStorage.getItem('angaza.safari_store')) return true;
      if(localStorage.getItem('angaza.shop_id')||localStorage.getItem('angaza.store_id')) return true;
      if(window.state && (state.role==='shop'||state.role==='seller'||state.shopId||state.storeId)) return true;
    }catch(e){}
    return false;
  }

  window.applyAngazaLiveRoleUI = function(){
    var shop = isShopAccount();
    var host = document.getElementById('angazaHostLiveBlock');
    var viewer = document.getElementById('angazaViewerLiveBlock');
    var notice = document.getElementById('angazaShopNotice');
    var label = document.getElementById('shopModeLabel');
    if(host) host.style.display = shop ? 'block' : 'none';
    if(notice) notice.style.display = shop ? 'none' : 'block';
    if(viewer) viewer.style.display = 'block';
    if(label) label.textContent = shop ? 'Duka (Muuzaji)' : 'Mteja';
  };

  window.isAngazaShopAccount = isShopAccount;

  document.addEventListener('DOMContentLoaded', function(){
    window.applyAngazaLiveRoleUI();
    var toggle = document.getElementById('btnToggleShopMode');
    if(toggle){
      toggle.addEventListener('click', function(){
        var cur = isShopAccount();
        localStorage.setItem('angaza.role', cur ? 'customer' : 'shop');
        window.applyAngazaLiveRoleUI();
      });
    }
    var btn = document.getElementById('btnStartLive');
    if(btn){
      btn.addEventListener('click', function(e){
        if(!isShopAccount()){
          e.preventDefault(); e.stopImmediatePropagation();
          alert('Sehemu hii ni kwa akaunti ya duka pekee. Ingia kwenye akaunti ya duka ili kuanza Live.');
        }
      }, true);
    }
  });
})();
</script>
`;
    c = c.replace('</body>', guard + '\n</body>');
  }

  fs.writeFileSync(file, c);
  console.log('✅ Imerekebishwa:', file);
}

patch('index.html');
patch('phase-abc-live.html');
