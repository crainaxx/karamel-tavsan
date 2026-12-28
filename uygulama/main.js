ObjC.import('Cocoa'); ObjC.import('WebKit');
// kept global so they are never garbage collected
var win, web, over, menu, target, timer, prefs, drag = null, moved = false, size = 300, flip = false, onTop = true;
var SIZES = { 'Küçük': 220, 'Orta': 300, 'Büyük': 420 };

// performSelector passes a true nil handler; a JS null here becomes a block that crashes when it is called
function js(code) { web.performSelectorWithObjectWithObject('evaluateJavaScript:completionHandler:', $(code), $()); }
function save() {
  var f = win.frame;
  prefs.setObjectForKey($([f.origin.x, f.origin.y, size, flip ? 1 : 0, onTop ? 1 : 0].join(',')), $('durum'));
}
function applyLevel() { win.setLevel(onTop ? 3 : -1); if (!onTop) win.orderFront(null); }
function applySize(s) {
  var f = win.frame, cx = f.origin.x + f.size.width / 2;
  size = s; win.setFrameDisplay($.NSMakeRect(cx - s / 2, f.origin.y, s, s), true); save();
}
function onScreen(x, y) {
  var ss = $.NSScreen.screens, n = ss.count;
  for (var i = 0; i < n; i++) {
    var r = ss.objectAtIndex(i).frame, cx = x + size / 2, cy = y + size / 3;
    if (cx > r.origin.x && cx < r.origin.x + r.size.width && cy > r.origin.y && cy < r.origin.y + r.size.height) return true;
  }
  return false;
}

ObjC.registerSubclass({
  name: 'TavsanHedef', superclass: 'NSObject', methods: {
    'zipla:': { types: ['void', ['id']], implementation: function (s) { js('tap()'); } },
    'havuc:': { types: ['void', ['id']], implementation: function (s) { js('want("eat")'); } },
    'bak:': { types: ['void', ['id']], implementation: function (s) { js('want("front")'); } },
    'don:': { types: ['void', ['id']], implementation: function (s) { flip = !flip; js('flip(' + flip + ')'); save(); } },
    'boyut:': { types: ['void', ['id']], implementation: function (s) { applySize(Number(s.tag)); } },
    'ustte:': { types: ['void', ['id']], implementation: function (s) { onTop = !onTop; s.setState(onTop ? 1 : 0); applyLevel(); save(); } },
    'kapat:': { types: ['void', ['id']], implementation: function (s) { $.NSApp.terminate(null); } },
    // clicks outside the rabbit itself go to whatever is behind it
    'fare:': { types: ['void', ['id']], implementation: function (t) {
      if (drag) return;
      var m = $.NSEvent.mouseLocation, f = win.frame;
      var x = (m.x - f.origin.x) / f.size.width, y = (m.y - f.origin.y) / f.size.height;
      if (flip) x = 1 - x;
      var body = Math.pow((x - .54) / .27, 2) + Math.pow((y - .27) / .27, 2) < 1;
      var head = Math.pow((x - .62) / .24, 2) + Math.pow((y - .50) / .26, 2) < 1;
      var out = !(body || head);
      if (win.ignoresMouseEvents != out) win.setIgnoresMouseEvents(out);
    } }
  }
});
ObjC.registerSubclass({
  name: 'TavsanYuzey', superclass: 'NSView', methods: {
    'acceptsFirstMouse:': { types: ['bool', ['id']], implementation: function (e) { return true; } },
    'mouseDown:': { types: ['void', ['id']], implementation: function (e) {
      var m = $.NSEvent.mouseLocation, f = win.frame;
      if (e.modifierFlags & 262144) { $.NSMenu.popUpContextMenuWithEventForView(menu, e, over); return; }
      drag = { x: m.x - f.origin.x, y: m.y - f.origin.y, sx: m.x, sy: m.y }; moved = false;
    } },
    'mouseDragged:': { types: ['void', ['id']], implementation: function (e) {
      if (!drag) return;
      var m = $.NSEvent.mouseLocation;
      if (!moved && Math.abs(m.x - drag.sx) + Math.abs(m.y - drag.sy) < 5) return;
      moved = true; win.setFrameOrigin($.NSMakePoint(m.x - drag.x, m.y - drag.y));
    } },
    'mouseUp:': { types: ['void', ['id']], implementation: function (e) {
      if (drag && !moved) js('tap()');
      if (moved) save();
      drag = null;
    } },
    'rightMouseDown:': { types: ['void', ['id']], implementation: function (e) { $.NSMenu.popUpContextMenuWithEventForView(menu, e, over); } }
  }
});

function item(m, title, sel) {
  var it = $.NSMenuItem.alloc.initWithTitleActionKeyEquivalent($(title), sel ? sel : null, $(''));
  if (sel) it.setTarget(target);
  m.addItem(it); return it;
}

function run(argv) {
  var res = argv[0], app = $.NSApplication.sharedApplication;
  app.setActivationPolicy(1);
  prefs = $.NSUserDefaults.alloc.initWithSuiteName($('com.karameltavsan.ayar'));
  var v = $.NSScreen.mainScreen.visibleFrame, x = v.origin.x + v.size.width - 380, y = v.origin.y;
  var old = ObjC.unwrap(prefs.stringForKey($('durum')));
  if (old) {
    var o = String(old).split(',').map(Number);
    if (o.length === 5 && !o.some(isNaN)) {
      size = o[2]; flip = o[3] === 1; onTop = o[4] === 1;
      if (onScreen(o[0], o[1])) { x = o[0]; y = o[1]; }
    }
  }
  var rect = $.NSMakeRect(x, y, size, size), inner = $.NSMakeRect(0, 0, size, size);
  win = $.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer(rect, 0, 2, false);
  win.setReleasedWhenClosed(false); win.setOpaque(false); win.setBackgroundColor($.NSColor.clearColor); win.setHasShadow(false);
  win.setCollectionBehavior(1 | 16 | 64);

  var conf = $.WKWebViewConfiguration.alloc.init;
  web = $.WKWebView.alloc.initWithFrameConfiguration(inner, conf);
  web.setValueForKey($.NSNumber.numberWithBool(false), $('drawsBackground'));
  web.setAutoresizingMask(18);
  var dir = $.NSURL.fileURLWithPath($(res));
  web.loadFileURLAllowingReadAccessToURL($.NSURL.URLWithString($(ObjC.unwrap(dir.absoluteString).replace(/\/?$/, '/') + 'index.html' + (flip ? '#ters' : ''))), dir);

  target = $.TavsanHedef.alloc.init;
  over = $.TavsanYuzey.alloc.initWithFrame(inner); over.setAutoresizingMask(18);
  var box = win.contentView; box.addSubview(web); box.addSubview(over);

  menu = $.NSMenu.alloc.initWithTitle($('Tavşan'));
  item(menu, 'Zıpla', 'zipla:'); item(menu, 'Havuç ver', 'havuc:'); item(menu, 'Bana bak', 'bak:');
  menu.addItem($.NSMenuItem.separatorItem);
  item(menu, 'Diğer tarafa dön', 'don:');
  var sub = $.NSMenu.alloc.initWithTitle($('Boyut'));
  Object.keys(SIZES).forEach(function (k) { item(sub, k, 'boyut:').setTag(SIZES[k]); });
  item(menu, 'Boyut', null).setSubmenu(sub);
  item(menu, 'Hep üstte dursun', 'ustte:').setState(onTop ? 1 : 0);
  menu.addItem($.NSMenuItem.separatorItem);
  item(menu, 'Kapat', 'kapat:');
  item(menu, 'Sürüm 1.1', null);

  applyLevel(); win.orderFrontRegardless;
  timer = $.NSTimer.scheduledTimerWithTimeIntervalTargetSelectorUserInfoRepeats(0.08, target, 'fare:', null, true);
  $.NSRunLoop.mainRunLoop.addTimerForMode(timer, $('kCFRunLoopCommonModes'));
  app.run;
}
