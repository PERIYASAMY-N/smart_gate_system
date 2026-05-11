// Global Utility for Date formatting
function formatDate(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    return date.toLocaleString();
}

// Fetch Stats
async function fetchStats() {
    const totalEl = document.getElementById('total-buses-stat');
    const insideEl = document.getElementById('inside-campus-stat');
    
    if (!totalEl || !insideEl) return;
    
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        totalEl.textContent = data.total_registered;
        insideEl.textContent = data.inside_campus;
    } catch (error) {
        console.error("Error fetching stats:", error);
    }
}

// Fetch Logs
async function fetchLogs() {
    const tbody = document.getElementById('logs-body');
    if (!tbody) return;
    
    try {
        const response = await fetch('/api/logs');
        const logs = await response.json();
        
        tbody.innerHTML = '';
        if (logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No logs recorded yet.</td></tr>';
            return;
        }
        
        logs.forEach(log => {
            const tr = document.createElement('tr');
            
            const statusBadge = log.status === 'Inside' 
                ? '<span class="badge badge-inside">Inside Campus</span>'
                : '<span class="badge badge-outside">Outside Campus</span>';
                
            tr.innerHTML = `
                <td>
                    <b>${log.bus_number || 'Unknown'}</b><br>
                    <small class="text-muted">${log.plate_number}</small>
                </td>
                <td>
                    ${log.driver_name || 'N/A'}<br>
                    <small class="text-muted">${log.boarding_point || 'N/A'}</small>
                </td>
                <td>${formatDate(log.entry_time)}</td>
                <td>${formatDate(log.exit_time)}</td>
                <td>${statusBadge}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (error) {
        console.error("Error fetching logs:", error);
    }
}

// Fetch Buses (Registration Page)
async function fetchBuses() {
    const tbody = document.getElementById('buses-body');
    if (!tbody) return;
    
    try {
        const response = await fetch('/api/buses');
        const buses = await response.json();
        
        tbody.innerHTML = '';
        
        if (buses.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No buses registered yet.</td></tr>';
            return;
        }
        
        buses.forEach(bus => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${bus.bus_number}</strong></td>
                <td><span class="badge" style="background:var(--light); border:1px solid var(--border); color:var(--text-main);">${bus.plate_number}</span></td>
                <td>${bus.driver_name}</td>
                <td>${bus.boarding_point}</td>
                <td>
                    <button class="btn btn-sm btn-secondary" onclick="editBus(${bus.id}, '${bus.bus_number}', '${bus.plate_number}', '${bus.driver_name}', '${bus.boarding_point}')">
                        <i class="fa-solid fa-pen"></i> Edit
                    </button>
                    <button class="btn btn-sm btn-danger" onclick="deleteBus(${bus.id})">
                        <i class="fa-solid fa-trash"></i> Delete
                    </button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (error) {
        console.error("Error fetching buses:", error);
    }
}

// Modal logic
function openModal() {
    const modal = document.getElementById('bus-modal');
    if(modal) {
        modal.classList.add('active');
        document.getElementById('bus-form').reset();
        document.getElementById('bus-id').value = '';
        document.getElementById('modal-title').innerText = 'Add New Bus';
    }
}

function closeModal() {
    const modal = document.getElementById('bus-modal');
    if(modal) modal.classList.remove('active');
}

function editBus(id, busNo, plateNo, driver, point) {
    const modal = document.getElementById('bus-modal');
    if(modal) {
        modal.classList.add('active');
        document.getElementById('bus-form').reset();
        
        document.getElementById('modal-title').innerText = 'Edit Bus';
        document.getElementById('bus-id').value = id;
        document.getElementById('bus_number').value = busNo;
        document.getElementById('plate_number').value = plateNo;
        document.getElementById('driver_name').value = driver;
        document.getElementById('boarding_point').value = point;
    }
}

// Form Submission
async function submitBus(e) {
    e.preventDefault();
    
    const id = document.getElementById('bus-id').value;
    const busData = {
        bus_number: document.getElementById('bus_number').value,
        plate_number: document.getElementById('plate_number').value.replace(/\s+/g, '').toUpperCase(),
        driver_name: document.getElementById('driver_name').value,
        boarding_point: document.getElementById('boarding_point').value
    };
    
    const url = id ? `/api/buses/${id}` : '/api/buses';
    const method = id ? 'PUT' : 'POST';
    
    try {
        const response = await fetch(url, {
            method: method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(busData)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            closeModal();
            fetchBuses();
        } else {
            alert("Error: " + result.error);
        }
    } catch (error) {
        console.error("Submit error:", error);
        alert("An error occurred. Please try again.");
    }
}

// Delete Bus
async function deleteBus(id) {
    if (!confirm('Are you sure you want to delete this bus?')) return;
    
    try {
        const response = await fetch(`/api/buses/${id}`, { method: 'DELETE' });
        if (response.ok) {
            fetchBuses();
        } else {
            alert('Failed to delete bus');
        }
    } catch (error) {
        console.error('Delete error:', error);
    }
}

// Close modal when clicking outside
window.onclick = function(event) {
    const modal = document.getElementById('bus-modal');
    if (event.target == modal) {
        closeModal();
    }
}
