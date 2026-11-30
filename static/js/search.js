(function () {
	'use strict';

	var form = document.getElementById('search-form');
	var input = document.getElementById('s');
	var out = document.getElementById('search-results');
	var status = document.getElementById('search-status');
	if (!form || !input || !out || !status) return;

	var params = new URLSearchParams(window.location.search);
	var query = (params.get('s') || '').trim();

	if (!query) {
		status.textContent = 'Enter a search term.';
		return;
	}

	input.value = query;
	document.title = 'Search: ' + query + ' | AIB';
	status.textContent = 'Searching…';

	fetch('/index.json')
		.then(function (response) { return response.json(); })
		.then(function (pages) {
			var needle = query.toLowerCase();
			var hits = pages.filter(function (page) {
				return (page.title + ' ' + page.text).toLowerCase().indexOf(needle) !== -1;
			});

			if (!hits.length) {
				status.textContent = 'No results for “' + query + '”.';
				return;
			}

			status.textContent = hits.length + (hits.length === 1 ? ' result' : ' results') + ' for “' + query + '”.';
			var list = document.createElement('ul');
			list.className = 'list-unstyled';

			hits.slice(0, 50).forEach(function (page) {
				var item = document.createElement('li');
				item.className = 'mb-4';

				var link = document.createElement('a');
				link.href = page.url;
				link.className = 'h5 text-decoration-none';
				link.textContent = page.title;
				item.appendChild(link);

				if (page.text) {
					var excerpt = document.createElement('p');
					excerpt.className = 'text-body-secondary mb-0 mt-1';
					excerpt.textContent = page.text.slice(0, 240) + (page.text.length > 240 ? '…' : '');
					item.appendChild(excerpt);
				}

				list.appendChild(item);
			});

			out.appendChild(list);
		})
		.catch(function () {
			status.textContent = 'Search is temporarily unavailable.';
		});
})();
