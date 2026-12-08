/* Pulse Wave extras: theme, keyboard shortcuts, queue, recently played,
 * now-playing highlight, Media Session and page title. Loaded after player.js. */
(function () {
    'use strict';

    var HISTORY_KEY = window.demoMode ? 'pulseWaveHistoryDemo' : 'pulseWaveHistory';
    var THEME_KEY = 'pulseWaveTheme';
    var VOLUME_KEY = 'pulseWaveVolume';
    var HISTORY_MAX = 12;
    var HISTORY_SHOWN = 6;
    var BASE_TITLE = 'Pulse Wave';

    function load(key, fallback) {
        try { var v = JSON.parse(localStorage.getItem(key)); return v == null ? fallback : v; } catch (e) { return fallback; }
    }
    function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} }
    function $(selector, root) { return (root || document).querySelector(selector); }
    function $$(selector, root) { return Array.prototype.slice.call((root || document).querySelectorAll(selector)); }
    function audioEl() { return document.getElementById('audio'); }
    function toast(text) { if (typeof showPlayerNotice === 'function') showPlayerNotice(text); }

    function artistOf(t) { return (t && (t.artist || (t.user && t.user.name))) || 'Unknown'; }
    function coverOf(t) { return (t && (t.cover || (t.artwork && t.artwork['150x150']))) || 'img/playlist.jpeg'; }
    function sameTrack(a, b) {
        if (!a || !b) return false;
        if (a.id && b.id) return String(a.id) === String(b.id);
        return a.title === b.title && artistOf(a) === artistOf(b);
    }
    // Keep only what is needed to play a track again later.
    function slim(t) {
        return { id: t.id, title: t.title, artist: artistOf(t), cover: coverOf(t), duration: t.duration, album: t.album, genre: t.genre, src: t.src };
    }

    /* ---------- Theme ---------- */
    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        document.documentElement.classList.toggle('dark', theme === 'dark');
        var meta = $('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', theme === 'light' ? '#f5f3fa' : '#131314');
        $$('[data-theme-toggle]').forEach(function (button) {
            var icon = $('.material-symbols-outlined', button);
            if (icon) icon.textContent = theme === 'light' ? 'dark_mode' : 'light_mode';
            button.setAttribute('aria-label', theme === 'light' ? 'Switch to dark theme' : 'Switch to light theme');
        });
    }
    function toggleTheme() {
        var next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
        applyTheme(next);
        try { localStorage.setItem(THEME_KEY, next); } catch (e) {}
    }

    /* ---------- Queue ---------- */
    var queuePanel = null;
    function queue() { if (!Array.isArray(window.queueTracks)) window.queueTracks = []; return window.queueTracks; }
    function queueChanged() { window.dispatchEvent(new CustomEvent('queuechange')); }
    function addToQueue(track) {
        if (!track) return;
        queue().push(slim(track));
        queueChanged();
        toast('Added to queue: ' + (track.title || 'Untitled'));
    }
    function buildQueuePanel() {
        queuePanel = document.createElement('section');
        queuePanel.className = 'queue-panel';
        queuePanel.setAttribute('role', 'dialog');
        queuePanel.setAttribute('aria-label', 'Play queue');
        queuePanel.hidden = true;
        queuePanel.innerHTML = '<header class="queue-head"><h3>Up next</h3><span class="queue-actions"><button type="button" class="queue-clear">Clear</button><button type="button" class="queue-close" aria-label="Close queue">&times;</button></span></header><div class="queue-now"></div><ol class="queue-list"></ol>';
        document.body.appendChild(queuePanel);
        $('.queue-close', queuePanel).addEventListener('click', toggleQueue);
        $('.queue-clear', queuePanel).addEventListener('click', function () { queue().length = 0; queueChanged(); });
        renderQueue();
    }
    function renderQueue() {
        if (!queuePanel) return;
        var list = $('.queue-list', queuePanel), now = $('.queue-now', queuePanel), items = queue();
        var current = typeof getCurrentTrack === 'function' ? getCurrentTrack() : null;
        now.textContent = current ? 'Now playing: ' + (current.title || 'Untitled') + ' \u2014 ' + artistOf(current) : '';
        list.innerHTML = '';
        if (!items.length) {
            var empty = document.createElement('li');
            empty.className = 'queue-empty';
            empty.textContent = 'The queue is empty. Use the queue button on any track to add it.';
            list.appendChild(empty);
            return;
        }
        items.forEach(function (track, index) {
            var li = document.createElement('li');
            li.className = 'queue-item';
            var img = document.createElement('img');
            img.src = coverOf(track); img.alt = ''; img.loading = 'lazy';
            var text = document.createElement('div');
            var title = document.createElement('b'); title.textContent = track.title || 'Untitled';
            var artist = document.createElement('small'); artist.textContent = artistOf(track);
            text.appendChild(title); text.appendChild(artist);
            var remove = document.createElement('button');
            remove.type = 'button'; remove.className = 'queue-remove'; remove.setAttribute('aria-label', 'Remove from queue'); remove.innerHTML = '&times;';
            remove.addEventListener('click', function () { items.splice(index, 1); queueChanged(); });
            li.appendChild(img); li.appendChild(text); li.appendChild(remove);
            list.appendChild(li);
        });
    }
    function toggleQueue() {
        if (!queuePanel) buildQueuePanel();
        queuePanel.hidden = !queuePanel.hidden;
        $$('[data-queue-toggle]').forEach(function (b) { b.setAttribute('aria-expanded', String(!queuePanel.hidden)); });
        if (!queuePanel.hidden) renderQueue();
    }

    /* ---------- Recently played ---------- */
    var history = load(HISTORY_KEY, []);
    if (!Array.isArray(history)) history = [];

    function renderHistory() {
        var section = document.getElementById('recent-section'), grid = document.getElementById('recent-grid');
        if (!section || !grid) return;
        section.hidden = history.length === 0;
        grid.innerHTML = '';
        history.slice(0, HISTORY_SHOWN).forEach(function (track, index) {
            var card = document.createElement('div');
            card.className = 'card';
            var wrap = document.createElement('div'); wrap.className = 'card-img-wrapper';
            var img = document.createElement('img'); img.className = 'card-img'; img.src = coverOf(track); img.alt = ''; img.loading = 'lazy';
            var play = document.createElement('button'); play.type = 'button'; play.className = 'card-play-btn'; play.setAttribute('aria-label', 'Play ' + (track.title || 'track'));
            play.innerHTML = '<span class="material-symbols-outlined" style="font-variation-settings: \'FILL\' 1;">play_arrow</span>';
            wrap.appendChild(img); wrap.appendChild(play);
            var title = document.createElement('div'); title.className = 'card-title'; title.textContent = track.title || 'Untitled';
            var sub = document.createElement('div'); sub.className = 'card-subtitle'; sub.textContent = artistOf(track);
            card.appendChild(wrap); card.appendChild(title); card.appendChild(sub);
            card.addEventListener('click', function () { setTrackList(history, index); playSong(track); });
            grid.appendChild(card);
        });
    }
    function remember(track) {
        var item = slim(track);
        history = [item].concat(history.filter(function (t) { return !sameTrack(t, item); })).slice(0, HISTORY_MAX);
        save(HISTORY_KEY, history);
        renderHistory();
    }

    /* ---------- Now playing: row highlight, title, Media Session ---------- */
    function currentTrack() { return typeof getCurrentTrack === 'function' ? getCurrentTrack() : null; }
    function isPlaying() { var a = audioEl(); return !!(a && !a.paused && a.getAttribute('src')); }

    function markRows() {
        var track = currentTrack();
        $$('.song-row').forEach(function (row) {
            var rowTrack = row._playlistTrack;
            var match = false;
            if (track) {
                if (rowTrack) match = sameTrack(rowTrack, track);
                else {
                    var t = $('.song-title', row), a = $('.song-artist', row);
                    match = !!t && t.firstChild && t.firstChild.textContent === track.title && (!a || a.textContent === artistOf(track));
                }
            }
            row.classList.toggle('is-current', match);
            var title = $('.song-title', row), eq = title && $('.eq', title);
            if (match && title && !eq) {
                eq = document.createElement('span');
                eq.className = 'eq'; eq.setAttribute('aria-hidden', 'true'); eq.innerHTML = '<i></i><i></i><i></i>';
                title.appendChild(eq);
            } else if (!match && eq) { eq.remove(); }
        });
    }
    function syncPlayState() {
        var playing = isPlaying(), track = currentTrack();
        document.body.classList.toggle('is-playing', playing);
        document.title = track ? (playing ? '\u25B6 ' : '') + (track.title || 'Untitled') + ' \u2014 ' + artistOf(track) + ' \u00B7 ' + BASE_TITLE : BASE_TITLE + ' \u2014 Music Player Template';
        if ('mediaSession' in navigator) navigator.mediaSession.playbackState = playing ? 'playing' : 'paused';
    }
    function setMediaSession(track) {
        if (!('mediaSession' in navigator) || typeof MediaMetadata === 'undefined') return;
        try {
            navigator.mediaSession.metadata = new MediaMetadata({ title: track.title || 'Untitled', artist: artistOf(track), album: track.album || '', artwork: [{ src: coverOf(track), sizes: '150x150' }] });
        } catch (e) {}
    }
    function setupMediaSession() {
        if (!('mediaSession' in navigator)) return;
        function handler(name, fn) { try { navigator.mediaSession.setActionHandler(name, fn); } catch (e) {} }
        handler('play', function () { var a = audioEl(); if (a && a.paused) togglePlay(); });
        handler('pause', function () { var a = audioEl(); if (a && !a.paused) togglePlay(); });
        handler('previoustrack', playPrevious);
        handler('nexttrack', playNext);
        handler('seekto', function (d) { var a = audioEl(); if (a && d && typeof d.seekTime === 'number') a.currentTime = d.seekTime; });
    }

    /* ---------- Row buttons and keyboard access ---------- */
    var scheduled = false;
    function decorate() {
        scheduled = false;
        $$('.song-row').forEach(function (row) {
            if (!row.hasAttribute('tabindex')) { row.tabIndex = 0; row.setAttribute('role', 'button'); }
            if (row.querySelector('[data-queue-action]')) return;
            var track = row._playlistTrack;
            if (!track) {
                var t = $('.song-title', row), a = $('.song-artist', row);
                if (t && window.localTracks) {
                    track = window.localTracks.filter(function (x) { return x.title === t.firstChild.textContent && (!a || x.artist === a.textContent); })[0];
                    if (track) row._playlistTrack = track;
                }
            }
            if (!track) return;
            var button = document.createElement('button');
            button.type = 'button'; button.className = 'song-action-btn queue-action-btn';
            button.dataset.queueAction = 'true'; button.title = 'Add to queue'; button.setAttribute('aria-label', 'Add to queue');
            button.innerHTML = '<span class="material-symbols-outlined">playlist_add</span>';
            button.addEventListener('click', function (event) { event.preventDefault(); event.stopPropagation(); addToQueue(row._playlistTrack); });
            row.appendChild(button);
        });
        $$('.card').forEach(function (card) {
            if (!card.hasAttribute('tabindex')) { card.tabIndex = 0; card.setAttribute('role', 'button'); }
        });
        markRows();
    }
    function scheduleDecorate() { if (!scheduled) { scheduled = true; requestAnimationFrame(decorate); } }

    /* ---------- Keyboard shortcuts ---------- */
    var HELP = 'Space play/pause \u00B7 \u2190 \u2192 seek \u00B7 \u2191 \u2193 volume \u00B7 N next \u00B7 P previous \u00B7 M mute \u00B7 S shuffle \u00B7 R repeat \u00B7 Q queue \u00B7 T theme \u00B7 / search';
    function onKey(e) {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        var t = e.target, tag = t && t.tagName;
        if ((tag === 'INPUT' && t.type !== 'range') || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
        if (t && t.type === 'range' && e.key.indexOf('Arrow') === 0) return;
        if ((e.key === 'Enter') && t && t.matches && t.matches('.song-row, .card')) { e.preventDefault(); t.click(); return; }
        var a = audioEl();
        switch (e.key) {
            case ' ':
                if (tag === 'BUTTON' || tag === 'A') return;
                e.preventDefault(); togglePlay(); break;
            case 'ArrowRight': if (a && isFinite(a.duration)) { e.preventDefault(); seekBy(5); } break;
            case 'ArrowLeft': if (a && isFinite(a.duration)) { e.preventDefault(); seekBy(-5); } break;
            case 'ArrowUp': e.preventDefault(); volumeBy(5); break;
            case 'ArrowDown': e.preventDefault(); volumeBy(-5); break;
            case 'n': case 'N': playNext(); break;
            case 'p': case 'P': playPrevious(); break;
            case 'm': case 'M': if (a) { a.muted = !a.muted; toast(a.muted ? 'Muted' : 'Unmuted'); } break;
            case 's': case 'S': toggleShuffle(); break;
            case 'r': case 'R': toggleRepeat(); break;
            case 'q': case 'Q': toggleQueue(); break;
            case 't': case 'T': toggleTheme(); break;
            case '/': e.preventDefault(); navigateTo('search'); var input = document.getElementById('search-input'); if (input) input.focus(); break;
            case '?': toast(HELP); break;
            case 'Escape': if (queuePanel && !queuePanel.hidden) toggleQueue(); break;
        }
    }
    function seekBy(seconds) {
        var a = audioEl();
        if (!a || !isFinite(a.duration)) return;
        a.currentTime = Math.max(0, Math.min(a.duration, a.currentTime + seconds));
    }
    function volumeBy(delta) {
        var slider = $('.volume-controls input[type="range"]');
        if (!slider) return;
        var value = Math.max(0, Math.min(100, Number(slider.value) + delta));
        changeVolume(value);
        slider.value = value;
        save(VOLUME_KEY, value);
    }

    /* ---------- Init ---------- */
    document.addEventListener('DOMContentLoaded', function () {
        var stored = null;
        try { stored = localStorage.getItem(THEME_KEY); } catch (e) {}
        applyTheme(stored === 'light' ? 'light' : 'dark');

        $$('[data-theme-toggle]').forEach(function (b) { b.addEventListener('click', toggleTheme); });
        $$('[data-queue-toggle]').forEach(function (b) { b.addEventListener('click', toggleQueue); });

        var slider = $('.volume-controls input[type="range"]');
        var savedVolume = load(VOLUME_KEY, null);
        if (slider) {
            if (typeof savedVolume === 'number') { slider.value = savedVolume; changeVolume(savedVolume); }
            slider.addEventListener('input', function () { save(VOLUME_KEY, Number(slider.value)); });
        }

        var a = audioEl();
        if (a) ['play', 'pause', 'ended'].forEach(function (name) { a.addEventListener(name, syncPlayState); });

        document.addEventListener('keydown', onKey);
        window.addEventListener('queuechange', renderQueue);
        window.addEventListener('trackchange', function (e) {
            var track = e.detail;
            if (track) { remember(track); setMediaSession(track); }
            markRows(); renderQueue(); syncPlayState();
        });

        var clear = document.getElementById('recent-clear');
        if (clear) clear.addEventListener('click', function () { history = []; save(HISTORY_KEY, history); renderHistory(); });

        var main = $('main');
        if (main) new MutationObserver(scheduleDecorate).observe(main, { childList: true, subtree: true });
        setupMediaSession();
        renderHistory();
        decorate();
    });

    window.toggleTheme = toggleTheme;
    window.toggleQueue = toggleQueue;
    window.addToQueue = addToQueue;
})();
