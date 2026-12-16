const graph = document.getElementById('mindmap-graph');
const nodesContainer = document.getElementById('mindmap-nodes');
const lines = document.getElementById('mindmap-lines');
const detailsTitle = document.getElementById('details-title');
const detailsDescription = document.getElementById('details-description');
const detailsRelations = document.getElementById('details-relations');
const searchInput = document.getElementById('mindmap-keywords');
const dateFrom = document.getElementById('mindmap-date-from');
const dateTo = document.getElementById('mindmap-date-to');
const result = document.getElementById('mindmap-result');
const pageStatus = document.getElementById('graph-page-status');
const pagePrevious = document.getElementById('graph-page-previous');
const pageNext = document.getElementById('graph-page-next');
const emptyMessage = document.getElementById('graph-empty');
const data = [...document.querySelectorAll('#mindmap-data .map-data')].map(element => ({
    ...element.dataset,
    relations: element.dataset.relations ? element.dataset.relations.split(',').filter(Boolean) : [],
}));
const byId = new Map(data.map(node => [node.id, node]));
const categories = [
    { type: 'category', categoryType: 'artiste', label: 'Artistes' },
    { type: 'category', categoryType: 'lieu', label: 'Lieux' },
    { type: 'category', categoryType: 'genre', label: 'Genres' },
    { type: 'category', categoryType: 'question', label: 'Questions' },
];
const typeNames = {
    artiste: 'Artiste', lieu: 'Lieu', genre: 'Genre', question: 'Question',
    interview: 'Interview', extrait: 'Extrait',
};
const pageSize = window.matchMedia('(max-width: 600px)').matches ? 4 : 8;
let activeType = 'all';
let selectedId = null;
let currentView = 'closed';
let currentPage = 0;
let zoom = 1;
const navigation = [];

function normaliserRecherche(texte) {
    return texte
        .toLocaleLowerCase('fr-FR')
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '');
}

function hasFilters() {
    return Boolean(searchInput.value.trim() || dateFrom.value || dateTo.value);
}

function matchesText(node) {
    const words = normaliserRecherche(searchInput.value).trim().split(/\s+/).filter(Boolean);
    return words.every(word => normaliserRecherche(node.search || '').includes(word));
}

function matchesDate(node) {
    if (!['interview', 'extrait'].includes(node.type)) return true;
    return (!dateFrom.value || (node.date && node.date >= dateFrom.value))
        && (!dateTo.value || (node.date && node.date <= dateTo.value));
}

function matchesSearch(node) {
    return matchesText(node) && matchesDate(node)
        && (activeType === 'all' || node.type === activeType);
}

function relatedTo(node) {
    return node.relations.map(id => byId.get(id)).filter(Boolean);
}

function saveNavigation() {
    navigation.push({
        activeType,
        currentPage,
        currentView,
        selectedId,
    });
}

function setActiveType(type) {
    activeType = type;
    document.querySelectorAll('.type-filter').forEach(button => {
        const active = button.dataset.type === type;
        button.classList.toggle('actif', active);
        button.setAttribute('aria-pressed', String(active));
    });
}

function detailFor(node) {
    if (!node) {
        detailsTitle.textContent = 'Carte mentale fermée';
        detailsDescription.textContent = 'Cliquez sur rec117 pour ouvrir la carte.';
        detailsRelations.replaceChildren();
        return;
    }

    detailsTitle.textContent = node.label;
    detailsDescription.textContent = `${typeNames[node.type]} · ${relatedTo(node).length} relation${relatedTo(node).length > 1 ? 's' : ''}`;
    detailsRelations.replaceChildren();

    if (node.fiche) {
        const openButton = document.createElement('button');
        openButton.type = 'button';
        openButton.className = 'relation relation--open';
        openButton.dataset.fiche = node.fiche;
        openButton.textContent = '▶ Ouvrir la vidéo';
        detailsRelations.appendChild(openButton);
    }
}

function getVisibleItems() {
    if (currentView === 'overview') return [];
    if (currentView === 'category') {
        return data.filter(node => node.type === activeType && matchesText(node));
    }
    if (currentView === 'item') {
        const selected = byId.get(selectedId);
        if (!selected) return [];
        return relatedTo(selected).filter(matchesDate);
    }
    if (currentView === 'search') return data.filter(matchesSearch);
    return [];
}

function getPage(items) {
    const pageCount = Math.max(1, Math.ceil(items.length / pageSize));
    currentPage = Math.min(currentPage, pageCount - 1);
    return {
        items: items.slice(currentPage * pageSize, (currentPage + 1) * pageSize),
        pageCount,
    };
}

function pointOnCircle(index, count, radius = 34) {
    const angle = -Math.PI / 2 + (index / Math.max(count, 1)) * Math.PI * 2;
    return { x: 50 + Math.cos(angle) * radius, y: 50 + Math.sin(angle) * radius };
}

function updateDetails(items) {
    const selected = currentView === 'item' ? byId.get(selectedId) : null;
    if (selected) {
        detailFor(selected);
        items.filter(node => node.id !== selected.id).forEach(node => {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = `relation relation--${node.type}`;
            button.textContent = `${node.fiche ? '▶ ' : ''}${node.label}`;
            if (node.fiche) {
                button.dataset.fiche = node.fiche;
            } else {
                button.addEventListener('click', () => openItem(node));
            }
            detailsRelations.appendChild(button);
        });
        return;
    }

    detailsRelations.replaceChildren();
    if (currentView === 'closed') {
        detailFor(null);
    } else if (currentView === 'overview') {
        detailsTitle.textContent = 'Choisissez une catégorie';
        detailsDescription.textContent = 'Sélectionnez un type de métadonnée pour commencer.';
    } else if (currentView === 'category') {
        detailsTitle.textContent = categories.find(category => category.categoryType === activeType)?.label || 'Résultats';
        detailsDescription.textContent = 'Choisissez un élément dans le graphe.';
    } else {
        detailsTitle.textContent = 'Résultats de recherche';
        detailsDescription.textContent = 'Choisissez un élément dans le graphe. Les dates s’appliquent aux vidéos.';
    }
}

function openCategory(type, save = true) {
    if (save) saveNavigation();
    setActiveType(type);
    currentView = 'category';
    selectedId = null;
    currentPage = 0;
    render();
}

function openItem(node, save = true) {
    if (save) saveNavigation();
    currentView = 'item';
    selectedId = node.id;
    currentPage = 0;
    render();
}

function render() {
    const mapOpen = currentView !== 'closed';
    const hasSearch = hasFilters();
    if (mapOpen && hasSearch && currentView === 'overview') currentView = 'search';

    let visibleItems = getVisibleItems();
    const { items: pageItems, pageCount } = getPage(visibleItems);
    const overviewCategories = currentView === 'overview'
        ? categories.map(category => ({
            ...category,
            count: data.filter(node => node.type === category.categoryType).length,
        }))
        : [];
    const positions = new Map();
    const coordinates = new Map();
    const isItemView = currentView === 'item';
    const selected = isItemView ? byId.get(selectedId) : null;

    nodesContainer.replaceChildren();
    lines.replaceChildren();
    graph.style.setProperty('--graph-zoom', zoom);

    if (currentView === 'overview' || currentView === 'category' || currentView === 'search') {
        positions.set('root', { x: 50, y: 50 });
        const ring = currentView === 'overview' ? 28 : 35;
        const ringItems = currentView === 'overview' ? overviewCategories : pageItems;
        ringItems.forEach((node, index) => positions.set(node.type === 'category' ? `category-${node.categoryType}` : node.id, pointOnCircle(index, ringItems.length, ring)));
    } else if (isItemView) {
        positions.set(selectedId, { x: 50, y: 50 });
        pageItems.forEach((node, index, list) => {
            positions.set(node.id, pointOnCircle(index, list.length, 28));
        });
    }

    {
        const root = document.createElement('button');
        root.type = 'button';
        root.className = 'graph-node graph-root';
        root.textContent = 'rec117';
        const action = currentView === 'closed'
            ? 'Ouvrir la carte mentale'
            : navigation.length
                ? 'Revenir à l’étape précédente'
                : 'Fermer la carte mentale';
        root.title = action;
        root.setAttribute('aria-label', action);
        root.style.left = '50%';
        root.style.top = isItemView ? '10%' : '50%';
        root.addEventListener('click', controlWithRoot);
        nodesContainer.appendChild(root);
        coordinates.set('root', { x: 50, y: 50 });
    }

    if (currentView === 'overview') {
        overviewCategories.forEach(category => {
            const element = document.createElement('button');
            element.type = 'button';
            element.className = 'graph-node graph-category';
            element.textContent = `${category.label} (${category.count})`;
            element.style.left = `${positions.get(`category-${category.categoryType}`).x}%`;
            element.style.top = `${positions.get(`category-${category.categoryType}`).y}%`;
            element.addEventListener('click', () => openCategory(category.categoryType));
            nodesContainer.appendChild(element);
            coordinates.set(`category-${category.categoryType}`, positions.get(`category-${category.categoryType}`));
        });
    } else {
        const graphItems = isItemView ? [selected, ...pageItems].filter(Boolean) : pageItems;
        graphItems.forEach(node => {
            const position = positions.get(node.id);
            if (!position) return;
            const element = document.createElement('button');
            element.type = 'button';
            element.className = `graph-node graph-${node.type}${selectedId === node.id ? ' selected' : ''}`;
            element.textContent = node.label;
            element.title = `${typeNames[node.type]} : ${node.label}`;
            element.style.left = `${position.x}%`;
            element.style.top = `${position.y}%`;
            if (node.fiche) element.dataset.fiche = node.fiche;
            element.addEventListener('click', () => {
                if (isItemView && selectedId === node.id) return;
                if (node.fiche) {
                    detailFor(node);
                } else {
                    openItem(node);
                }
            });
            nodesContainer.appendChild(element);
            coordinates.set(node.id, position);
        });
    }

    if (currentView === 'overview') {
        overviewCategories.forEach(category => {
            const position = coordinates.get(`category-${category.categoryType}`);
            const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            line.setAttribute('x1', '50%');
            line.setAttribute('y1', '50%');
            line.setAttribute('x2', `${position.x}%`);
            line.setAttribute('y2', `${position.y}%`);
            lines.appendChild(line);
        });
    } else if (isItemView) {
        pageItems.forEach(node => {
            const from = coordinates.get(selectedId);
            const to = coordinates.get(node.id);
            if (!from || !to) return;
            const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            line.setAttribute('x1', `${from.x}%`);
            line.setAttribute('y1', `${from.y}%`);
            line.setAttribute('x2', `${to.x}%`);
            line.setAttribute('y2', `${to.y}%`);
            line.classList.add('highlight');
            lines.appendChild(line);
        });
    } else if (currentView === 'category' || currentView === 'search') {
        pageItems.forEach(node => {
            const position = coordinates.get(node.id);
            if (!position) return;
            const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            line.setAttribute('x1', '50%');
            line.setAttribute('y1', '50%');
            line.setAttribute('x2', `${position.x}%`);
            line.setAttribute('y2', `${position.y}%`);
            lines.appendChild(line);
        });
    }

    const total = currentView === 'overview' ? overviewCategories.length : visibleItems.length;
    const shown = currentView === 'overview' ? overviewCategories.length : pageItems.length;
    result.textContent = currentView === 'closed'
        ? 'Carte fermée'
        : `${shown} élément${shown > 1 ? 's' : ''} affiché${shown > 1 ? 's' : ''} sur ${total}`;
    pageStatus.textContent = pageCount > 1
        ? `Page ${currentPage + 1} / ${pageCount}`
        : '';
    pagePrevious.disabled = !mapOpen || currentPage === 0;
    pageNext.disabled = !mapOpen || currentPage >= pageCount - 1;
    emptyMessage.hidden = !(mapOpen && currentView !== 'overview' && visibleItems.length === 0);
    emptyMessage.textContent = hasFilters()
        ? 'Aucun résultat pour cette recherche. Les dates ne filtrent que les vidéos.'
        : 'Aucun élément dans cette catégorie.';
    updateDetails(pageItems);
}

function controlWithRoot() {
    if (currentView === 'closed') {
        setActiveType('all');
        currentView = hasFilters() ? 'search' : 'overview';
        selectedId = null;
        currentPage = 0;
        render();
        return;
    }

    const previous = navigation.pop();
    if (previous) {
        setActiveType(previous.activeType);
        currentPage = previous.currentPage;
        currentView = previous.currentView;
        selectedId = previous.selectedId;
        render();
        return;
    }

    setActiveType('all');
    currentView = 'closed';
    selectedId = null;
    currentPage = 0;
    render();
}

document.querySelectorAll('.type-filter').forEach(button => button.addEventListener('click', () => {
    const type = button.dataset.type;
    if (type === 'all') {
        saveNavigation();
        setActiveType('all');
        currentView = hasFilters() ? 'search' : 'overview';
        selectedId = null;
        currentPage = 0;
        render();
    } else {
        openCategory(type);
    }
}));

[searchInput, dateFrom, dateTo].forEach(input => input.addEventListener('input', () => {
    if (currentView !== 'search') saveNavigation();
    currentView = hasFilters() ? 'search' : 'overview';
    selectedId = null;
    currentPage = 0;
    render();
}));

document.getElementById('mindmap-reset').addEventListener('click', () => {
    searchInput.value = '';
    dateFrom.value = '';
    dateTo.value = '';
    navigation.length = 0;
    setActiveType('all');
    currentView = 'overview';
    selectedId = null;
    currentPage = 0;
    render();
});

pagePrevious.addEventListener('click', () => {
    currentPage = Math.max(0, currentPage - 1);
    render();
});
pageNext.addEventListener('click', () => {
    currentPage += 1;
    render();
});
document.getElementById('graph-zoom-in').addEventListener('click', () => { zoom = Math.min(1.35, zoom + .1); render(); });
document.getElementById('graph-zoom-out').addEventListener('click', () => { zoom = Math.max(.75, zoom - .1); render(); });
document.getElementById('graph-zoom-reset').addEventListener('click', () => { zoom = 1; render(); });

render();
