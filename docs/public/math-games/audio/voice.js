/*!
 * 数学游戏童声语音 - 共享模块
 * 用法：<script src="audio/voice.js"></script>
 *   Voice.right()   -> 你真棒！（答对一题）
 *   Voice.level()   -> 你真是太棒啦！我们继续下一关吧！（本关通关）
 *   Voice.finish()  -> 你真是太棒啦！全部关卡都完成啦！（全部通关）
 *
 * 设计要点：
 * 1. 预加载全部音频，避免首次点击时的加载延迟
 * 2. 同一音效重复触发时从头播放（不叠加）
 * 3. 浏览器自动播放策略：首次用户交互后自动解锁
 * 4. 静音开关记录在 localStorage，孩子睡着时可关
 * 5. 无音频文件时静默降级（不抛错、不影响游戏）
 */
(function (global) {
  'use strict';

  var BASE = (function () {
    // 兼容从 audio/ 同级目录引用；用当前脚本的 URL 定位资源目录
    var s = document.currentScript;
    if (s && s.src) return s.src.replace(/voice\.js.*$/, '');
    return 'audio/';
  })();

  var FILES = {
    right: 'right.wav',
    level: 'level.wav',
    finish: 'finish.wav'
  };

  var MUTE_KEY = 'math_game_voice_muted';
  var muted = false;
  try { muted = localStorage.getItem(MUTE_KEY) === '1'; } catch (e) {}

  var cache = {};
  var unlocked = false;
  var pending = null;

  function preload() {
    Object.keys(FILES).forEach(function (k) {
      try {
        var a = new Audio();
        a.preload = 'auto';
        a.src = BASE + FILES[k];
        cache[k] = a;
      } catch (e) {}
    });
  }

  function play(key) {
    if (muted) return;
    var a = cache[key];
    if (!a) return;
    try {
      // 每次从头播放，允许重叠打断
      a.pause();
      a.currentTime = 0;
      var p = a.play();
      if (p && typeof p.catch === 'function') {
        p.catch(function () {
          // 自动播放被拦截：记下，等首次交互再播
          pending = key;
          unlock();
        });
      }
    } catch (e) {}
  }

  function unlock() {
    if (unlocked) return;
    unlocked = true;
    ['pointerdown', 'touchstart', 'keydown', 'click'].forEach(function (ev) {
      document.removeEventListener(ev, onFirst, true);
    });
    if (pending) {
      var k = pending;
      pending = null;
      setTimeout(function () { play(k); }, 0);
    }
  }

  function onFirst() { unlock(); }

  function init() {
    preload();
    ['pointerdown', 'touchstart', 'keydown', 'click'].forEach(function (ev) {
      document.addEventListener(ev, onFirst, true);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  global.Voice = {
    right: function () { play('right'); },
    level: function () { play('level'); },
    finish: function () { play('finish'); },
    play: play,
    isMuted: function () { return muted; },
    setMuted: function (v) {
      muted = !!v;
      try { localStorage.setItem(MUTE_KEY, muted ? '1' : '0'); } catch (e) {}
      if (muted) {
        Object.keys(cache).forEach(function (k) {
          try { cache[k].pause(); } catch (e) {}
        });
      }
    },
    toggleMute: function () { this.setMuted(!muted); return muted; }
  };
})(window);
