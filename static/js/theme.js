(function () {
	'use strict';

	var key = 'aib-theme';
	var root = document.documentElement;
	var button = document.getElementById('theme-toggle');

	function current() {
		return root.getAttribute('data-bs-theme') === 'dark' ? 'dark' : 'light';
	}

	function apply(theme) {
		root.setAttribute('data-bs-theme', theme);
		if (button) {
			var dark = theme === 'dark';
			button.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
			button.setAttribute('aria-pressed', dark ? 'true' : 'false');
			button.title = button.getAttribute('aria-label');
			var icon = button.querySelector('i');
			if (icon) {
				icon.className = 'bi ' + (dark ? 'bi-sun' : 'bi-moon-stars');
			}
		}
		document.dispatchEvent(new CustomEvent('aib:themechange', { detail: { theme: theme } }));
	}

	apply(current());

	if (button) {
		button.addEventListener('click', function () {
			var next = current() === 'dark' ? 'light' : 'dark';
			try {
				localStorage.setItem(key, next);
			} catch (error) {
				/* storage can be disabled; the toggle still works for this visit */
			}
			apply(next);
		});
	}

	if (window.matchMedia) {
		var media = window.matchMedia('(prefers-color-scheme: dark)');
		var onChange = function (event) {
			var stored = null;
			try {
				stored = localStorage.getItem(key);
			} catch (error) {
				/* ignore */
			}
			if (!stored) {
				apply(event.matches ? 'dark' : 'light');
			}
		};
		if (media.addEventListener) {
			media.addEventListener('change', onChange);
		} else if (media.addListener) {
			media.addListener(onChange);
		}
	}
})();
