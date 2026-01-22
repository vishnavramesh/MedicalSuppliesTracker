const API_BASE = 'http://localhost:8000/api';

// State
let map;
let locations = [];
let packages = [];
let inventory = [];
let detailedShipments = [];
let currentTab = 'map';
let currentUser = null;
let authHeader = null;

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    initLogin();
    initMap();
    initTabs();
    initModals();
    loadInitialData();
    updateUserStatus();
});

// Login system
function initLogin() {
    const loginModal = document.getElementById('login-modal');
    const loginForm = document.getElementById('login-form');
    const loginBtn = document.getElementById('login-btn');
    const logoutBtn = document.getElementById('logout-btn');
    
    // Check if already logged in
    const savedAuth = localStorage.getItem('auth');
    if (savedAuth) {
        try {
            const auth = JSON.parse(savedAuth);
            authHeader = `Basic ${btoa(`${auth.username}:${auth.password}`)}`;
            currentUser = auth;
            updateUserStatus();
        } catch (e) {
            localStorage.removeItem('auth');
        }
    }
    
    // Login button click
    loginBtn.addEventListener('click', () => {
        loginModal.classList.add('active');
        document.getElementById('login-username').value = '';
        document.getElementById('login-password').value = '';
    });
    
    // Logout button click
    logoutBtn.addEventListener('click', () => {
        currentUser = null;
        authHeader = null;
        localStorage.removeItem('auth');
        updateUserStatus();
    });
    
    // Close modal
    document.querySelector('#login-modal .close').addEventListener('click', () => {
        loginModal.classList.remove('active');
    });
    
    // Login form submission
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('login-username').value.trim();
        const password = document.getElementById('login-password').value.trim();
        
        if (!username || !password) {
            alert('Please enter both username and password');
            return;
        }
        
        authHeader = `Basic ${btoa(`${username}:${password}`)}`;
        
        try {
            // Test authentication by trying to create a comment (which requires auth)
            // But first, let's just save the credentials and test when actually needed
            currentUser = { username, password };
            localStorage.setItem('auth', JSON.stringify(currentUser));
            
            // Test with a simple request
            const testResponse = await fetch(`${API_BASE}/locations`, {
                headers: { 'Authorization': authHeader }
            });
            
            if (testResponse.ok) {
                loginModal.classList.remove('active');
                updateUserStatus();
                alert('Login successful!');
            } else {
                // Still save but warn
                alert('Login credentials saved. You may need to login when adding comments.');
                loginModal.classList.remove('active');
                updateUserStatus();
            }
        } catch (error) {
            console.error('Login error:', error);
            // Still allow login, credentials will be tested when needed
            currentUser = { username, password };
            localStorage.setItem('auth', JSON.stringify(currentUser));
            loginModal.classList.remove('active');
            updateUserStatus();
            alert('Login credentials saved. You may need to verify when adding comments.');
        }
    });
}

function updateUserStatus() {
    const userStatus = document.getElementById('user-status');
    const loginBtn = document.getElementById('login-btn');
    const logoutBtn = document.getElementById('logout-btn');
    
    if (currentUser) {
        userStatus.textContent = `Logged in as: ${currentUser.username}`;
        loginBtn.style.display = 'none';
        logoutBtn.style.display = 'inline-block';
    } else {
        userStatus.textContent = '';
        loginBtn.style.display = 'inline-block';
        logoutBtn.style.display = 'none';
    }
}

function requireLogin() {
    if (!currentUser) {
        const loginModal = document.getElementById('login-modal');
        loginModal.classList.add('active');
        alert('Please login to add comments');
        return false;
    }
    return true;
}

// Initialize map with Google Maps-like styling
function initMap() {
    // Calculate bounds based on all locations to prevent wrapping
    const defaultBounds = [[-90, -180], [90, 180]]; // Will be updated when locations load
    
    map = L.map('map', {
        center: [42.2808, -83.7430],
        zoom: 6,
        minZoom: 2,
        maxZoom: 19,
        worldCopyJump: false,
        maxBounds: defaultBounds,
        maxBoundsViscosity: 1.0 // Prevent dragging outside bounds
    });
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 19,
        noWrap: true // Prevent tile wrapping
    }).addTo(map);
    
    // Bounds will be updated when locations load
    
    const style = document.createElement('style');
    style.textContent = '.leaflet-container { background: #f5f5f5; }';
    document.head.appendChild(style);
}

// Initialize tabs
function initTabs() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const tab = btn.dataset.tab;
            switchTab(tab);
        });
    });
}

function switchTab(tab) {
    currentTab = tab;
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    
    document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
    const tabElement = document.getElementById(`${tab}-tab`);
    if (tabElement) {
        tabElement.classList.add('active');
    }
    
    if (tab === 'map') {
        renderMap();
    } else if (tab === 'inventory') {
        renderInventory();
    } else if (tab === 'packages') {
        renderPackages();
    } else if (tab === 'shipments') {
        renderShipments();
    } else if (tab === 'estimator') {
        loadLocationsForAutocomplete('estimate-origin-locations');
        loadLocationsForAutocomplete('estimate-destination-locations');
    }
}

// Initialize modals
function initModals() {
    const addItemModal = document.getElementById('add-item-modal');
    document.getElementById('add-item-btn').addEventListener('click', () => {
        addItemModal.classList.add('active');
        loadLocationsForSelect('item-location');
    });
    
    document.querySelector('#add-item-modal .close').addEventListener('click', () => {
        addItemModal.classList.remove('active');
    });
    
    document.getElementById('add-item-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        await createInventoryItem();
        addItemModal.classList.remove('active');
    });
    
    const createPackageModal = document.getElementById('create-package-modal');
    document.getElementById('create-package-btn').addEventListener('click', () => {
        createPackageModal.classList.add('active');
        loadLocationsForAutocomplete('origin-locations');
        loadLocationsForAutocomplete('destination-locations');
        loadReadyItemsForPackage();
    });
    
    document.querySelector('#create-package-modal .close').addEventListener('click', () => {
        createPackageModal.classList.remove('active');
    });
    
    document.getElementById('create-package-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        await createPackage();
        // Don't close modal here - let createPackage handle it after success
    });
    
    const commentModal = document.getElementById('comment-modal');
    document.querySelector('#comment-modal .close').addEventListener('click', () => {
        commentModal.classList.remove('active');
    });
    
    document.getElementById('comment-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const packageId = document.getElementById('comment-package-id').value;
        const comment = document.getElementById('comment-text').value;
        if (comment.trim()) {
            await addComment(packageId, comment);
        }
    });
    
    document.getElementById('refresh-map').addEventListener('click', () => {
        updateMap();
    });
    
    document.getElementById('track-btn').addEventListener('click', async () => {
        const trackingNum = document.getElementById('tracking-input').value;
        if (trackingNum) {
            await trackPackage(trackingNum);
        }
    });
    
    document.getElementById('location-filter').addEventListener('change', renderInventory);
    document.getElementById('ready-filter').addEventListener('change', renderInventory);
    
    // Shipment estimator
    document.getElementById('add-estimate-item-btn').addEventListener('click', addEstimateItem);
    document.getElementById('estimate-shipment-btn').addEventListener('click', estimateShipment);
    

    // Sidebar expand/collapse
    const expandBtn = document.getElementById('expand-sidebar-btn');
    if (expandBtn) {
        expandBtn.addEventListener('click', toggleSidebar);
    }
    setupSidebarResize();
    // Set default dates
    const today = new Date().toISOString().split('T')[0];
    const nextWeek = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];
    document.getElementById('estimate-ship-date').value = today;
    document.getElementById('estimate-arrival-date').value = nextWeek;
}

// Load initial data
async function loadInitialData() {
    await Promise.all([
        loadLocations(),
        loadPackages(),
        loadInventory(),
        loadDetailedShipments()
    ]);
    updateStats();
    renderMap();
    updateMapBounds();
}

// Update map bounds based on loaded locations
function updateMapBounds() {
    if (!map || locations.length === 0) return;
    
    try {
        // Create bounds from all locations
        const latlngs = locations.map(loc => [loc.latitude, loc.longitude]);
        const bounds = L.latLngBounds(latlngs);
        
        // Add padding to bounds (10% on each side)
        const sw = bounds.getSouthWest();
        const ne = bounds.getNorthEast();
        const latPadding = (ne.lat - sw.lat) * 0.1;
        const lngPadding = (ne.lng - sw.lng) * 0.1;
        
        const paddedBounds = L.latLngBounds(
            [sw.lat - latPadding, sw.lng - lngPadding],
            [ne.lat + latPadding, ne.lng + lngPadding]
        );
        
        // Set max bounds to prevent wrapping
        map.setMaxBounds(paddedBounds);
        
        // Calculate appropriate min zoom to prevent seeing multiple copies
        const zoom = map.getBoundsZoom(paddedBounds, false);
        map.setMinZoom(Math.max(2, zoom - 1));
        
        // Ensure we're not zoomed out too far
        if (map.getZoom() < map.getMinZoom()) {
            map.setZoom(map.getMinZoom());
        }
    } catch (e) {
        console.error('Error updating map bounds:', e);
    }
}

// API calls
async function fetchWithAuth(url, options = {}) {
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };
    
    if (authHeader) {
        headers['Authorization'] = authHeader;
    }
    
    return fetch(url, { ...options, headers });
}

async function loadLocations() {
    try {
        const response = await fetchWithAuth(`${API_BASE}/locations`);
        locations = await response.json();
        updateLocationFilter();
    } catch (error) {
        console.error('Error loading locations:', error);
    }
}

async function loadPackages() {
    try {
        const response = await fetchWithAuth(`${API_BASE}/packages`);
        packages = await response.json();
    } catch (error) {
        console.error('Error loading packages:', error);
    }
}

async function loadInventory() {
    try {
        const response = await fetchWithAuth(`${API_BASE}/inventory`);
        inventory = await response.json();
    } catch (error) {
        console.error('Error loading inventory:', error);
    }
}

async function loadDetailedShipments() {
    try {
        const response = await fetchWithAuth(`${API_BASE}/shipments/detailed`);
        detailedShipments = await response.json();
    } catch (error) {
        console.error('Error loading detailed shipments:', error);
    }
}

async function createInventoryItem() {
    const itemData = {
        item_name: document.getElementById('item-name').value,
        item_type: document.getElementById('item-type').value,
        quantity: parseInt(document.getElementById('item-quantity').value),
        location_id: parseInt(document.getElementById('item-location').value),
        description: document.getElementById('item-description').value || null
    };
    
    try {
        const response = await fetchWithAuth(`${API_BASE}/inventory`, {
            method: 'POST',
            body: JSON.stringify(itemData)
        });
        
        if (response.ok) {
            document.getElementById('add-item-form').reset();
            await loadInventory();
            updateStats();
            renderInventory();
        }
    } catch (error) {
        console.error('Error creating inventory item:', error);
        alert('Failed to create inventory item');
    }
}

function findLocationIdByName(name) {
    const location = locations.find(loc => loc.name === name);
    return location ? location.id : null;
}

function loadReadyItemsForPackage() {
    const readyItems = inventory.filter(item => item.ready_to_ship);
    const itemsList = document.getElementById('package-items-list');
    itemsList.innerHTML = '';
    
    if (readyItems.length === 0) {
        itemsList.innerHTML = '<p style="color: var(--text-muted);">No items ready to ship</p>';
        return;
    }
    
    readyItems.forEach(item => {
        const div = document.createElement('div');
        div.style.marginBottom = '0.5rem';
        div.innerHTML = `
            <label style="display: flex; align-items: center; gap: 0.5rem;">
                <input type="checkbox" data-item-id="${item.id}" data-item-name="${item.item_name}" data-quantity="${item.quantity}">
                <span>${item.item_name} (Qty: ${item.quantity})</span>
            </label>
        `;
        itemsList.appendChild(div);
    });
}

async function createPackage() {
    const originName = document.getElementById('package-origin').value.trim();
    const destName = document.getElementById('package-destination').value.trim();
    
    if (!originName || !destName) {
        alert('Please select both origin and destination locations.');
        return;
    }
    
    const originId = findLocationIdByName(originName);
    const destId = findLocationIdByName(destName);
    
    if (!originId || !destId) {
        alert('Please select valid locations from the dropdown. Make sure the names match exactly.');
        return;
    }
    
    const selectedItems = Array.from(document.querySelectorAll('#package-items-list input[type="checkbox"]:checked'));
    const itemQuantities = {};
    const itemsList = [];
    
    selectedItems.forEach(checkbox => {
        const itemName = checkbox.dataset.itemName;
        const quantity = parseInt(checkbox.dataset.quantity);
        itemQuantities[itemName] = quantity;
        itemsList.push(`${itemName} (${quantity})`);
    });
    
    const manualQuantities = document.getElementById('package-item-quantities').value.trim();
    if (manualQuantities) {
        try {
            const manual = JSON.parse(manualQuantities);
            Object.assign(itemQuantities, manual);
        } catch (e) {
            alert('Invalid JSON format for quantities. Please use format: {"Item Name": quantity}');
            return;
        }
    }
    
    // If no items selected and no manual quantities, still allow creation
    if (Object.keys(itemQuantities).length === 0) {
        itemQuantities['General Supplies'] = 1;
        itemsList.push('General Supplies (1)');
    }
    
    const packageData = {
        origin_id: originId,
        destination_id: destId,
        items: itemsList.join(', ') || 'Manual entry',
        item_quantities: itemQuantities
    };
    
    try {
        console.log('Creating package with data:', packageData);
        const response = await fetchWithAuth(`${API_BASE}/packages`, {
            method: 'POST',
            body: JSON.stringify(packageData)
        });
        
        const responseData = await response.json();
        
        if (response.ok) {
            // Close modal
            document.getElementById('create-package-modal').classList.remove('active');
            
            // Clear form
            document.getElementById('package-origin').value = '';
            document.getElementById('package-destination').value = '';
            document.getElementById('package-item-quantities').value = '';
            document.querySelectorAll('#package-items-list input[type="checkbox"]').forEach(cb => cb.checked = false);
            
            // Reload data
            await Promise.all([
                loadPackages(),
                loadDetailedShipments()
            ]);
            
            updateStats();
            renderMap();
            renderPackages();
            renderShipments();
            
            alert('Shipment created successfully!');
        } else {
            alert(`Failed to create shipment: ${responseData.detail || 'Unknown error'}`);
            console.error('Error response:', responseData);
        }
    } catch (error) {
        console.error('Error creating package:', error);
        alert('Failed to create shipment. Please check the console for details.');
    }
}

async function markInventoryItem(itemId, ready, userName) {
    userName = userName || currentUser?.username || prompt('Enter your name:') || 'User';
    
    try {
        const response = await fetchWithAuth(`${API_BASE}/inventory/${itemId}/mark`, {
            method: 'PUT',
            body: JSON.stringify({
                ready_to_ship: ready,
                marked_by: userName
            })
        });
        
        if (response.ok) {
            await Promise.all([
                loadInventory(),
                loadDetailedShipments()
            ]);
            updateStats();
            renderInventory();
            renderShipments();
            
            // If marking ready, refresh shipments tab if it's active
            if (currentTab === 'shipments') {
                renderShipments();
            }
        }
    } catch (error) {
        console.error('Error marking inventory item:', error);
    }
}

async function addComment(packageId, comment) {
    if (!currentUser || !authHeader) {
        alert('Please login to add comments');
        return;
    }
    
    try {
        const response = await fetchWithAuth(`${API_BASE}/packages/${packageId}/comments`, {
            method: 'POST',
            body: JSON.stringify({ comment })
        });
        
        if (response.ok) {
            await loadDetailedShipments();
            document.getElementById('comment-modal').classList.remove('active');
            document.getElementById('comment-text').value = '';
            renderShipments();
        } else if (response.status === 401) {
            alert('Authentication failed. Please login again.');
            currentUser = null;
            authHeader = null;
            localStorage.removeItem('auth');
            updateUserStatus();
            document.getElementById('login-modal').classList.add('active');
        } else {
            const error = await response.json();
            alert(`Failed to add comment: ${error.detail || 'Unknown error'}`);
        }
    } catch (error) {
        console.error('Error adding comment:', error);
        alert('Failed to add comment. Please try again.');
    }
}

function openCommentModal(packageId) {
    if (!requireLogin()) {
        return;
    }
    document.getElementById('comment-package-id').value = packageId;
    document.getElementById('comment-modal').classList.add('active');
}

async function trackPackage(trackingNumber) {
    try {
        const response = await fetchWithAuth(`${API_BASE}/packages/${trackingNumber}`);
        const package = await response.json();
        
        switchTab('packages');
        await loadPackages();
        renderPackages();
        
        const card = document.querySelector(`[data-tracking="${trackingNumber}"]`);
        if (card) {
            card.scrollIntoView({ behavior: 'smooth', block: 'center' });
            card.style.borderColor = 'var(--accent-primary)';
            setTimeout(() => {
                card.style.borderColor = '';
            }, 2000);
        }
    } catch (error) {
        console.error('Error tracking package:', error);
        alert('Package not found');
    }
}

// Render functions
function renderMap() {
    // Update bounds when rendering
    updateMapBounds();
    
    map.eachLayer(layer => {
        if (layer instanceof L.Marker || layer instanceof L.Polyline) {
            map.removeLayer(layer);
        }
    });
    
    locations.forEach(loc => {
        const isWarehouse = loc.location_type === 'university' || loc.location_type === 'distribution_center';
        const iconColor = isWarehouse ? '#6c7ae0' : '#00b894';
        
        const marker = L.marker([loc.latitude, loc.longitude], {
            icon: L.divIcon({
                className: 'location-marker',
                html: `<div style="width: 20px; height: 20px; background: ${iconColor}; border-radius: 50%; border: 2px solid white; box-shadow: 0 2px 4px rgba(0,0,0,0.3);"></div>`,
                iconSize: [20, 20]
            })
        }).addTo(map);
        
        marker.bindPopup(`<strong>${loc.name}</strong><br>${loc.address}<br><em>${loc.location_type}</em>`);
    });
    
    packages.filter(p => p.status !== 'delivered').forEach(package => {
        const origin = locations.find(l => l.id === package.origin_id);
        const dest = locations.find(l => l.id === package.destination_id);
        
        if (origin && dest) {
            const color = package.color_code || '#4a9eff';
            
            L.polyline([
                [origin.latitude, origin.longitude],
                [dest.latitude, dest.longitude]
            ], { 
                color, 
                weight: 4, 
                opacity: 0.7 
            }).addTo(map);
            
            if (package.current_latitude && package.current_longitude) {
                const packageMarker = L.marker(
                    [package.current_latitude, package.current_longitude],
                    { icon: getPackageIcon(package.status) }
                ).addTo(map);
                
                const delayText = package.delay_hours > 0 ? 
                    `<br><strong style="color: var(--error);">Delayed: ${package.delay_hours.toFixed(1)}h</strong>` : '';
                
                packageMarker.bindPopup(`
                    <strong>${package.tracking_number}</strong><br>
                    To: ${dest.name}<br>
                    Status: ${package.status}<br>
                    ETA: ${new Date(package.estimated_arrival).toLocaleString()}${delayText}
                `);
            }
        }
    });
    
    renderShipmentList();
}

function getPackageIcon(status) {
    const color = status === 'delayed' ? '#e17055' : 
                 status === 'in_transit' ? '#fdcb6e' : '#6c7ae0';
    
    return L.divIcon({
        className: 'package-marker',
        html: `<div style="width: 20px; height: 20px; background: ${color}; border-radius: 50%; border: 2px solid white; box-shadow: 0 2px 4px rgba(0,0,0,0.3);"></div>`,
        iconSize: [20, 20]
    });
}

function renderShipmentList() {
    const list = document.getElementById('shipment-list');
    const activePackages = packages.filter(p => p.status !== 'delivered');
    
    list.innerHTML = activePackages.length === 0 ? 
        '<p style="color: var(--text-muted); text-align: center; padding: 2rem;">No active shipments</p>' :
        activePackages.map(pkg => {
            const origin = locations.find(l => l.id === pkg.origin_id);
            const dest = locations.find(l => l.id === pkg.destination_id);
            const delayText = pkg.delay_hours > 0 ? 
                `<div style="color: var(--error); margin-top: 0.25rem;">⚠ Delayed: ${pkg.delay_hours.toFixed(1)}h</div>` : '';
            
            return `
                <div class="shipment-card" onclick="switchTab('packages')" style="border-left: 4px solid ${pkg.color_code || '#6c7ae0'};">
                    <div class="card-header">
                        <div class="card-title">${pkg.tracking_number}</div>
                        <div class="card-status status-${pkg.status.replace('_', '-')}">${pkg.status}</div>
                    </div>
                    <div class="card-details">
                        <div><strong>To:</strong> ${dest?.name || 'Unknown'}</div>
                        <div><strong>From:</strong> ${origin?.name || 'Unknown'}</div>
                        <div><strong>ETA:</strong> ${new Date(pkg.estimated_arrival).toLocaleString()}</div>
                        ${delayText}
                    </div>
                </div>
            `;
        }).join('');
}

function renderInventory() {
    const list = document.getElementById('inventory-list');
    const locationFilter = document.getElementById('location-filter').value;
    const readyFilter = document.getElementById('ready-filter').checked;
    
    let filtered = inventory;
    
    if (locationFilter) {
        filtered = filtered.filter(item => item.location_id === parseInt(locationFilter));
    }
    
    if (readyFilter) {
        filtered = filtered.filter(item => item.ready_to_ship);
    }
    
    list.innerHTML = filtered.length === 0 ? 
        '<p style="color: var(--text-muted); text-align: center; padding: 2rem;">No inventory items</p>' :
        filtered.map(item => {
            const location = locations.find(l => l.id === item.location_id);
            const markedText = item.marked_by ? 
                `<div style="font-size: 0.75rem; color: var(--success); margin-top: 0.25rem;">✓ Marked by ${item.marked_by} at ${new Date(item.marked_at).toLocaleString()}</div>` : '';
            
            return `
                <div class="inventory-card">
                    <div class="card-header">
                        <div class="card-title">${item.item_name}</div>
                        ${item.ready_to_ship ? '<div class="card-status status-ready">Ready</div>' : ''}
                    </div>
                    <div class="card-details">
                        <div><strong>Type:</strong> ${item.item_type}</div>
                        <div><strong>Quantity:</strong> ${item.quantity}</div>
                        <div><strong>Location:</strong> ${location?.name || 'Unknown'}</div>
                        ${item.description ? `<div><strong>Description:</strong> ${item.description}</div>` : ''}
                        ${markedText}
                    </div>
                    <button class="mark-btn ${item.ready_to_ship ? 'marked' : ''}" 
                            onclick="markInventoryItem(${item.id}, ${!item.ready_to_ship}, '${currentUser?.username || 'User'}')">
                        ${item.ready_to_ship ? '✓ Marked Ready' : 'Mark Ready to Ship'}
                    </button>
                </div>
            `;
        }).join('');
}

function renderPackages() {
    const list = document.getElementById('packages-list');
    
    list.innerHTML = packages.length === 0 ? 
        '<p style="color: var(--text-muted); text-align: center; padding: 2rem;">No packages tracked</p>' :
        packages.map(pkg => {
            const origin = locations.find(l => l.id === pkg.origin_id);
            const dest = locations.find(l => l.id === pkg.destination_id);
            const delayText = pkg.delay_hours > 0 ? 
                `<div style="color: var(--error); margin-top: 0.25rem;">⚠ Delayed: ${pkg.delay_hours.toFixed(1)}h</div>` : '';
            
            let quantitiesText = '';
            if (pkg.item_quantities) {
                try {
                    const quantities = JSON.parse(pkg.item_quantities);
                    quantitiesText = Object.entries(quantities).map(([name, qty]) => 
                        `<div><strong>${name}:</strong> ${qty}</div>`
                    ).join('');
                } catch (e) {
                    quantitiesText = pkg.item_quantities;
                }
            }
            
            return `
                <div class="package-card" data-tracking="${pkg.tracking_number}" 
                     onclick="map.setView([${pkg.current_latitude || origin?.latitude || 42.28}, ${pkg.current_longitude || origin?.longitude || -83.74}], 8); switchTab('map');"
                     style="border-left: 4px solid ${pkg.color_code || '#6c7ae0'};">
                    <div class="card-header">
                        <div class="card-title">To: ${dest?.name || 'Unknown'}</div>
                        <div class="card-status status-${pkg.status.replace('_', '-')}">${pkg.status}</div>
                    </div>
                    <div class="card-details">
                        <div><strong>Tracking:</strong> ${pkg.tracking_number}</div>
                        <div><strong>From:</strong> ${origin?.name || 'Unknown'}</div>
                        <div><strong>Created:</strong> ${new Date(pkg.created_at).toLocaleString()}</div>
                        <div><strong>ETA:</strong> ${new Date(pkg.estimated_arrival).toLocaleString()}</div>
                        ${pkg.actual_arrival ? `<div><strong>Delivered:</strong> ${new Date(pkg.actual_arrival).toLocaleString()}</div>` : ''}
                        ${delayText}
                        ${quantitiesText ? `<div style="margin-top: 0.5rem;"><strong>Quantities:</strong>${quantitiesText}</div>` : ''}
                    </div>
                </div>
            `;
        }).join('');
}

function renderShipments() {
    const tbody = document.getElementById('shipments-tbody');
    
    if (!tbody) {
        console.error('Shipments table body not found');
        return;
    }
    
    if (!detailedShipments || detailedShipments.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 2rem; color: var(--text-muted);">No shipments</td></tr>';
        return;
    }
    
    tbody.innerHTML = detailedShipments.map(shipment => {
        const quantities = shipment.item_quantities || {};
        const quantitiesText = Object.entries(quantities).map(([name, qty]) => 
            `${name}: ${qty}`
        ).join(', ') || 'N/A';
        
        const markedBy = [...new Set(shipment.marked_by || [])].join(', ') || 'None';
        const comments = shipment.comments || [];
        const commentsText = comments.length > 0 
            ? `${comments.length} comment(s)` 
            : 'No comments';
        
        return `
            <tr style="border-left: 4px solid ${shipment.color_code || '#6c7ae0'};">
                <td>
                    <span class="color-indicator" style="background: ${shipment.color_code || '#6c7ae0'};"></span>
                    ${shipment.tracking_number}
                </td>
                <td><strong>${shipment.destination}</strong></td>
                <td><span class="card-status status-${shipment.status.replace('_', '-')}">${shipment.status}</span></td>
                <td class="quantities-cell">${quantitiesText}</td>
                <td>${markedBy}</td>
                <td>
                    ${commentsText}
                    <button class="comment-btn" onclick="openCommentModal(${shipment.id})">Add Comment</button>
                    ${comments.length > 0 ? `<div style="margin-top: 0.5rem; font-size: 0.75rem; color: var(--text-muted);">${comments.map(c => `<div style="margin-bottom: 0.25rem; display: flex; align-items: center; gap: 0.5rem; padding: 0.25rem; background: var(--bg-secondary); border-radius: 4px;"><strong>${c.username || 'Unknown'}:</strong> ${c.comment} <button class="btn-secondary" onclick="deleteComment(${c.id}, ${shipment.id})" style="padding: 0.2rem 0.4rem; font-size: 0.65rem; margin-left: auto;">Delete</button></div>`).join('')}</div>` : ''}
                </td>
            </tr>
        `;
    }).join('');
}

// Utility functions
function updateStats() {
    const activeShipments = packages.filter(p => p.status !== 'delivered').length;
    const readyItems = inventory.filter(i => i.ready_to_ship).length;
    
    document.getElementById('active-shipments').textContent = activeShipments;
    document.getElementById('ready-items').textContent = readyItems;
}

function updateLocationFilter() {
    const select = document.getElementById('location-filter');
    select.innerHTML = '<option value="">All Locations</option>' +
        locations.map(loc => `<option value="${loc.id}">${loc.name}</option>`).join('');
}

function loadLocationsForSelect(selectId) {
    const select = document.getElementById(selectId);
    select.innerHTML = locations.map(loc => 
        `<option value="${loc.id}">${loc.name}</option>`
    ).join('');
}

function loadLocationsForAutocomplete(datalistId) {
    const datalist = document.getElementById(datalistId);
    datalist.innerHTML = locations.map(loc => 
        `<option value="${loc.name}">${loc.name} - ${loc.address}</option>`
    ).join('');
}

function updateMap() {
    loadPackages().then(() => {
        if (currentTab === 'map') {
            renderMap();
        }
    });
}

// Shipment Estimator Functions
let estimateItems = [];

function addEstimateItem() {
    const itemDiv = document.createElement('div');
    itemDiv.className = 'estimate-item-row';
    itemDiv.style.cssText = 'display: flex; gap: 0.5rem; margin-bottom: 0.5rem; align-items: center;';
    
    const itemId = Date.now();
    itemDiv.innerHTML = `
        <div style="flex: 2; display: flex; flex-direction: column;">
            <label style="font-size: 0.7rem; color: var(--text-muted); margin-bottom: 0.25rem;">Material Name</label>
            <input type="text" placeholder="Material Name" class="estimate-material-name" style="padding: 0.5rem; border: 1px solid var(--border-color); border-radius: 4px;">
        </div>
        <div style="flex: 1; display: flex; flex-direction: column;">
            <label style="font-size: 0.7rem; color: var(--text-muted); margin-bottom: 0.25rem;">Quantity</label>
            <input type="number" placeholder="Quantity" class="estimate-quantity" min="1" value="1" style="padding: 0.5rem; border: 1px solid var(--border-color); border-radius: 4px;">
        </div>
        <div style="flex: 1; display: flex; flex-direction: column;">
            <label style="font-size: 0.7rem; color: var(--text-muted); margin-bottom: 0.25rem;">Expiration Date</label>
            <input type="date" class="estimate-expiration" style="padding: 0.5rem; border: 1px solid var(--border-color); border-radius: 4px;">
        </div>
        <div style="flex: 1; display: flex; flex-direction: column;">
            <label style="font-size: 0.7rem; color: var(--text-muted); margin-bottom: 0.25rem;">Weight/Unit (kg)</label>
            <input type="number" placeholder="Weight/unit (kg)" class="estimate-weight" min="0" step="0.01" value="0.1" style="padding: 0.5rem; border: 1px solid var(--border-color); border-radius: 4px;">
        </div>
        <div style="display: flex; align-items: flex-end;">
            <button type="button" class="btn-secondary" onclick="removeEstimateItem(this)" style="padding: 0.5rem;">Remove</button>
        </div>
    `;
    
    document.getElementById('estimate-items-list').appendChild(itemDiv);
}

function removeEstimateItem(btn) {
    btn.parentElement.remove();
}

async function estimateShipment() {
    const originName = document.getElementById('estimate-origin').value.trim();
    const destName = document.getElementById('estimate-destination').value.trim();
    const budget = parseFloat(document.getElementById('estimate-budget').value);
    const shipDate = document.getElementById('estimate-ship-date').value;
    const arrivalDate = document.getElementById('estimate-arrival-date').value;
    const priority = document.getElementById('estimate-priority').value;
    
    if (!originName || !destName) {
        alert('Please select both origin and destination');
        return;
    }
    
    if (!budget || budget <= 0) {
        alert('Please enter a valid budget');
        return;
    }
    
    if (!shipDate || !arrivalDate) {
        alert('Please select both shipping and arrival dates');
        return;
    }
    
    // Collect items
    const itemRows = document.querySelectorAll('.estimate-item-row');
    const items = [];
    
    itemRows.forEach(row => {
        const name = row.querySelector('.estimate-material-name').value.trim();
        const quantity = parseInt(row.querySelector('.estimate-quantity').value);
        const expiration = row.querySelector('.estimate-expiration').value;
        const weight = parseFloat(row.querySelector('.estimate-weight').value) || 0.1;
        
        if (name && quantity > 0 && expiration) {
            items.push({
                material_name: name,
                quantity: quantity,
                expiration_date: expiration,
                weight_per_unit: weight
            });
        }
    });
    
    if (items.length === 0) {
        alert('Please add at least one material to ship');
        return;
    }
    
    const originId = findLocationIdByName(originName);
    const destId = findLocationIdByName(destName);
    
    if (!originId || !destId) {
        alert('Please select valid locations from the dropdown');
        return;
    }
    
    const requestData = {
        origin_id: originId,
        destination_id: destId,
        items: items,
        budget: budget,
        shipping_date: shipDate,
        arrival_date: arrivalDate,
        priority: priority
    };
    
    try {
        const response = await fetchWithAuth(`${API_BASE}/shipments/estimate`, {
            method: 'POST',
            body: JSON.stringify(requestData)
        });
        
        if (response.ok) {
            const result = await response.json();
            displayEstimateResults(result);
        } else {
            const error = await response.json();
            alert(`Error: ${error.detail || 'Failed to get estimates'}`);
        }
    } catch (error) {
        console.error('Error estimating shipment:', error);
        alert('Failed to get shipping estimates');
    }
}

function displayEstimateResults(result) {
    const resultsDiv = document.getElementById('estimate-results');
    const optionsDiv = document.getElementById('estimate-options-list');
    
    resultsDiv.style.display = 'block';
    
    // Display options
    optionsDiv.innerHTML = result.options.map((opt, index) => {
        const isBest = index === 0;
        const isOverBudget = opt.estimated_cost > result.budget;
        const badge = isBest ? '<span class="card-status status-ready" style="margin-left: 0.5rem;">BEST</span>' : '';
        
        return `
            <div class="package-card" style="margin-bottom: 1rem; border-left: 4px solid ${isBest ? '#00b894' : '#6c7ae0'}; ${isOverBudget ? 'opacity: 0.7;' : ''}">
                <div class="card-header">
                    <div class="card-title">${opt.carrier} - ${opt.service_type} ${badge}</div>
                    <div style="font-size: 1.2rem; font-weight: 600; color: ${isOverBudget ? 'var(--error)' : 'var(--success)'};">
                        $${opt.estimated_cost.toFixed(2)}
                    </div>
                </div>
                <div class="card-details">
                    <div><strong>Estimated Days:</strong> ${opt.estimated_days} days</div>
                    <div><strong>Reliability:</strong> ${(opt.reliability_score * 100).toFixed(0)}%</div>
                    <div><strong>Best Ship Date:</strong> ${new Date(opt.best_ship_date).toLocaleDateString()}</div>
                    ${opt.expires_before_arrival.length > 0 ? 
                        `<div style="color: var(--error); margin-top: 0.5rem;"><strong>⚠ Expires Before Arrival:</strong> ${opt.expires_before_arrival.join(', ')}</div>` : ''}
                    ${isOverBudget ? `<div style="color: var(--error); margin-top: 0.5rem;">Over budget by $${(opt.estimated_cost - result.budget).toFixed(2)}</div>` : ''}
                </div>
            </div>
        `;
    }).join('');
    
    // Budget analysis
    const budgetDiv = document.getElementById('estimate-budget-analysis');
    budgetDiv.innerHTML = `
        <div class="package-card">
            <h4>Budget Analysis</h4>
            <div class="card-details">
                <div><strong>Total Weight:</strong> ${result.total_weight_kg} kg</div>
                <div><strong>Distance:</strong> ${result.distance_km.toFixed(0)} km</div>
                <div><strong>Budget:</strong> $${result.budget.toFixed(2)}</div>
                <div><strong>Options Under Budget:</strong> ${result.under_budget_count}</div>
                <div><strong>Options Over Budget:</strong> ${result.over_budget_count}</div>
            </div>
        </div>
    `;
    
    // Suggestions
    const suggestionsDiv = document.getElementById('estimate-suggestions');
    if (result.suggestions && result.suggestions.length > 0) {
        suggestionsDiv.innerHTML = `
            <div class="package-card" style="border-left: 4px solid var(--warning);">
                <h4>Cost Reduction Suggestions</h4>
                <div class="card-details">
                    ${result.suggestions.map(s => `
                        <div style="margin-bottom: 0.5rem;">
                            <strong>${s.action}:</strong> ${s.current_weight} → Reduce by ${s.suggested_reduction} 
                            (Estimated savings: ${s.estimated_savings})
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    } else {
        suggestionsDiv.innerHTML = '';
    }
    
    // Scroll to results
    resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Expose for onclick handlers
window.markInventoryItem = markInventoryItem;
window.switchTab = switchTab;
window.openCommentModal = openCommentModal;
window.removeEstimateItem = removeEstimateItem;
// Delete comment function
async function deleteComment(commentId, packageId) {
    if (!confirm('Are you sure you want to delete this comment?')) {
        return;
    }
    
    try {
        const response = await fetchWithAuth(`${API_BASE}/comments/${commentId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            await loadDetailedShipments();
            renderShipments();
        } else {
            alert('Failed to delete comment');
        }
    } catch (error) {
        console.error('Error deleting comment:', error);
        alert('Failed to delete comment');
    }
}

// Toggle sidebar expand/collapse
let sidebarExpanded = false;
let sidebarCollapsed = false;

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const mapContainer = document.querySelector('.map-container');
    const expandIcon = document.getElementById('expand-icon');
    
    if (!sidebar || !mapContainer || !expandIcon) return;
    
    if (sidebarCollapsed) {
        // Expand from collapsed state
        sidebar.classList.remove('collapsed');
        sidebar.style.width = '420px';
        mapContainer.style.marginLeft = '0';
        expandIcon.textContent = '◀';
        sidebarCollapsed = false;
        sidebarExpanded = false;
    } else if (sidebarExpanded) {
        // Collapse from expanded state
        sidebar.style.width = '420px';
        mapContainer.style.marginLeft = '0';
        expandIcon.textContent = '◀';
        sidebarExpanded = false;
    } else {
        // Expand to the right
        sidebar.style.width = '800px';
        mapContainer.style.marginLeft = '0';
        expandIcon.textContent = '◀◀';
        sidebarExpanded = true;
        
        // Invalidate map size so it adjusts
        if (map) {
            setTimeout(() => {
                map.invalidateSize();
            }, 100);
        }
    }
}

// Add double-click to fully collapse
function setupSidebarResize() {
    const sidebar = document.getElementById('sidebar');
    if (!sidebar) return;
    
    let startX, startWidth;
    
    sidebar.addEventListener('dblclick', (e) => {
        if (e.target.closest('.sidebar-header')) {
            toggleSidebarCollapse();
        }
    });
    
    // Add resize handle if it doesn't exist
    let resizeHandle = sidebar.querySelector('.sidebar-resize-handle');
    if (!resizeHandle) {
        resizeHandle = document.createElement('div');
        resizeHandle.className = 'sidebar-resize-handle';
        resizeHandle.addEventListener('mousedown', startResize);
        sidebar.appendChild(resizeHandle);
    }
}

function toggleSidebarCollapse() {
    const sidebar = document.getElementById('sidebar');
    const mapContainer = document.querySelector('.map-container');
    const expandIcon = document.getElementById('expand-icon');
    
    if (sidebarCollapsed) {
        sidebar.classList.remove('collapsed');
        sidebar.style.width = '420px';
        mapContainer.style.marginLeft = '0';
        expandIcon.textContent = '◀';
        sidebarCollapsed = false;
        sidebarExpanded = false;
    } else {
        sidebar.classList.add('collapsed');
        sidebar.style.width = '60px';
        mapContainer.style.marginLeft = '60px';
        expandIcon.textContent = '▶';
        sidebarCollapsed = true;
        sidebarExpanded = false;
    }
}

function startResize(e) {
    e.preventDefault();
    const sidebar = document.getElementById('sidebar');
    const mapContainer = document.querySelector('.map-container');
    
    startX = e.clientX;
    startWidth = parseInt(document.defaultView.getComputedStyle(sidebar).width, 10);
    
    document.addEventListener('mousemove', doResize);
    document.addEventListener('mouseup', stopResize);
}

function doResize(e) {
    const sidebar = document.getElementById('sidebar');
    const mapContainer = document.querySelector('.map-container');
    const expandIcon = document.getElementById('expand-icon');
    
    const width = startWidth + e.clientX - startX;
    const minWidth = 300;
    const maxWidth = window.innerWidth * 0.8;
    
    if (width >= minWidth && width <= maxWidth) {
        sidebar.style.width = width + 'px';
        mapContainer.style.marginLeft = '0';
        sidebarCollapsed = false;
        sidebarExpanded = width > 500;
        expandIcon.textContent = sidebarExpanded ? '◀◀' : '◀';
        
        // Invalidate map size so it adjusts
        if (map) {
            setTimeout(() => {
                map.invalidateSize();
            }, 100);
        }
    }
}

function stopResize() {
    document.removeEventListener('mousemove', doResize);
    document.removeEventListener('mouseup', stopResize);
}

window.deleteComment = deleteComment;
