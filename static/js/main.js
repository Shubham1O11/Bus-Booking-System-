/* ── BusBook Main JS ─────────────────────────────────────────────────── */

// ── NAVBAR HAMBURGER ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const hamburger = document.getElementById('hamburger');
  const navLinks  = document.querySelector('.nav-links');
  if (hamburger && navLinks) {
    hamburger.addEventListener('click', () => {
      navLinks.style.display = navLinks.style.display === 'flex' ? 'none' : 'flex';
    });
  }

  // Auto-dismiss messages after 5s
  document.querySelectorAll('.alert').forEach(el => {
    setTimeout(() => el.remove(), 5000);
  });

  // Active nav link highlight
  const path = window.location.pathname;
  document.querySelectorAll('.nav-links a').forEach(link => {
    if (link.getAttribute('href') === path) link.classList.add('active');
  });
});

// ── SEARCH PAGE: date default ──────────────────────────────────────────────
(function setDefaultDate() {
  const d = document.querySelector('input[name="date"]');
  if (d && !d.value) {
    d.value = new Date().toISOString().split('T')[0];
    d.min   = new Date().toISOString().split('T')[0];
  }
})();

// ── SEAT MAP ───────────────────────────────────────────────────────────────
const SeatMap = (() => {
  let selectedSeats = new Set();
  let scheduleId    = null;
  let farePerSeat   = 0;
  let pollInterval  = null;
  let lastPollTime  = null;

  function init(sid, fare) {
    scheduleId = sid;
    farePerSeat = parseFloat(fare);
    bindSeatClicks();
    startPolling();
  }

  function bindSeatClicks() {
    document.querySelectorAll('.seat-cell.available').forEach(cell => {
      cell.addEventListener('click', () => toggleSeat(cell));
    });
  }

  function toggleSeat(cell) {
    const id     = cell.dataset.seatId;
    const num    = cell.dataset.seatNum;
    const status = cell.dataset.status;

    if (status === 'booked' || status === 'blocked') return;

    if (selectedSeats.has(id)) {
      selectedSeats.delete(id);
      cell.classList.remove('selected');
      cell.classList.add('available');
    } else {
      selectedSeats.add(id);
      cell.classList.remove('available');
      cell.classList.add('selected');
    }
    updateSummary();
  }

  function updateSummary() {
    const container = document.getElementById('selected-seats-display');
    const countEl   = document.getElementById('selected-count');
    const totalEl   = document.getElementById('total-fare');
    const proceedBtn = document.getElementById('proceed-btn');
    const seatIdsInput = document.getElementById('seat-ids-input');

    const seats = Array.from(document.querySelectorAll('.seat-cell.selected'));
    const count = seats.length;

    if (container) {
      if (count === 0) {
        container.innerHTML = '<p class="no-seats-msg">No seats selected</p>';
      } else {
        container.innerHTML = seats.map(s =>
          `<span class="selected-tag"><i class="fas fa-chair"></i>${s.dataset.seatNum}</span>`
        ).join('');
      }
    }
    if (countEl) countEl.textContent = count;
    if (totalEl) totalEl.textContent = '₹' + (count * farePerSeat).toLocaleString('en-IN');
    if (proceedBtn) proceedBtn.disabled = count === 0;
    if (seatIdsInput) seatIdsInput.value = Array.from(selectedSeats).join(',');
  }

  // ── POLLING: fetch seat status every 5 seconds ──────────────────────────
  function startPolling() {
    if (!scheduleId) return;
    poll(); // immediate first call
    pollInterval = setInterval(poll, 5000);
  }

  function stopPolling() {
    if (pollInterval) clearInterval(pollInterval);
  }

  async function poll() {
    try {
      const res  = await fetch(`/api/seats/${scheduleId}/status/`);
      const data = await res.json();
      applyUpdates(data.seats);
      lastPollTime = new Date();
      updatePollStatus();
    } catch (e) {
      console.warn('Seat poll failed:', e);
    }
  }

  function applyUpdates(serverSeats) {
    serverSeats.forEach(serverSeat => {
      const cell = document.querySelector(`.seat-cell[data-seat-id="${serverSeat.id}"]`);
      if (!cell) return;

      const currentStatus = cell.dataset.status;
      const newStatus     = serverSeat.status;

      // Only update if changed and not currently selected by this user
      if (currentStatus !== newStatus && !selectedSeats.has(String(serverSeat.id))) {
        cell.dataset.status = newStatus;

        // Remove all status classes
        cell.classList.remove('available', 'booked', 'blocked', 'selected');
        cell.classList.add(newStatus);

        if (newStatus === 'booked' && currentStatus === 'available') {
          // Flash animation — just booked by someone else
          cell.classList.add('just-booked');
          cell.removeEventListener('click', handleClick);
          setTimeout(() => cell.classList.remove('just-booked'), 700);
          showSeatTakenToast(serverSeat.seat_number);
        }

        if (newStatus === 'available' && currentStatus === 'booked') {
          // Seat freed up (cancellation)
          cell.addEventListener('click', () => toggleSeat(cell));
        }
      }
    });
    // Update available count display
    const availEl = document.getElementById('available-count');
    if (availEl) {
      const available = serverSeats.filter(s => s.status === 'available').length;
      availEl.textContent = available;
    }
  }

  function updatePollStatus() {
    const el = document.getElementById('poll-status-text');
    if (el && lastPollTime) {
      el.textContent = `Last updated: ${lastPollTime.toLocaleTimeString()}`;
    }
  }

  function showSeatTakenToast(seatNum) {
    const toast = document.createElement('div');
    toast.className = 'alert alert-error';
    toast.style.cssText = 'position:fixed;bottom:20px;left:50%;transform:translateX(-50%);z-index:9999;min-width:300px;';
    toast.innerHTML = `<i class="fas fa-exclamation-circle"></i> Seat ${seatNum} was just booked by someone else!
      <button class="alert-close" onclick="this.parentElement.remove()"><i class="fas fa-times"></i></button>`;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
  }

  // Stop polling when leaving page
  window.addEventListener('beforeunload', stopPolling);

  return { init, updateSummary };
})();


// ── PROCEED BUTTON: build URL with selected seat IDs ──────────────────────
function proceedToConfirm(confirmUrl) {
  const seatIds = document.getElementById('seat-ids-input')?.value;
  if (!seatIds) {
    alert('Please select at least one seat!');
    return;
  }
  window.location.href = `${confirmUrl}?seats=${encodeURIComponent(seatIds)}`;
}


// ── CANCEL MODAL ───────────────────────────────────────────────────────────
function openCancelModal(bookingId) {
  const overlay = document.getElementById('cancel-modal');
  if (overlay) {
    overlay.classList.add('open');
    overlay.dataset.bookingId = bookingId;
  }
}

function closeCancelModal() {
  const overlay = document.getElementById('cancel-modal');
  if (overlay) overlay.classList.remove('open');
}

function submitCancelModal() {
  const overlay = document.getElementById('cancel-modal');
  const bookingId = overlay?.dataset.bookingId;
  const reason  = document.getElementById('cancel-reason')?.value || 'Cancelled by user';
  if (!bookingId) return;

  const form = document.createElement('form');
  form.method = 'POST';
  form.action = `/booking/${bookingId}/cancel/`;

  const csrf = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
  form.innerHTML = `<input type="hidden" name="csrfmiddlewaretoken" value="${csrf}">
                    <input type="hidden" name="reason" value="${reason}">`;
  document.body.appendChild(form);
  form.submit();
}

// ── SEARCH TABS (home page) ────────────────────────────────────────────────
document.querySelectorAll('.stab').forEach(btn => {
  btn.addEventListener('click', function() {
    document.querySelectorAll('.stab').forEach(b => b.classList.remove('active'));
    this.classList.add('active');
  });
});

// ── CSRF helper ───────────────────────────────────────────────────────────
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}
