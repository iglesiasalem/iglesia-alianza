(function () {
  'use strict';

  // ── Mobile menu toggle ───────────────────────────────────────────
  var menuBtn = document.getElementById('mobile-menu-btn');
  var mobileMenu = document.getElementById('mobile-menu');
  if (menuBtn && mobileMenu) {
    menuBtn.addEventListener('click', function () {
      var expanded = menuBtn.getAttribute('aria-expanded') === 'true' ? false : true;
      menuBtn.setAttribute('aria-expanded', expanded);
      mobileMenu.classList.toggle('hidden');
    });
  }

  // ── Toast auto-dismiss ───────────────────────────────────────────
  document.querySelectorAll('.toast').forEach(function (el) {
    setTimeout(function () {
      el.style.opacity = '0';
      el.style.transition = 'opacity 0.3s ease';
      setTimeout(function () { el.remove(); }, 300);
    }, 5000);
  });

  // ── Smooth scroll for anchor links ───────────────────────────────
  document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
    anchor.addEventListener('click', function (e) {
      var href = anchor.getAttribute('href');
      if (!href || href === '#') return;
      var target = document.querySelector(href);
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });

  // ── IntersectionObserver: fade-in on scroll ──────────────────────
  if ('IntersectionObserver' in window) {
    var animElements = document.querySelectorAll('.animate-fade-in');
    if (animElements.length) {
      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('opacity-100');
            entry.target.classList.remove('opacity-0');
            observer.unobserve(entry.target);
          }
        });
      }, { threshold: 0.1 });
      animElements.forEach(function (el) { observer.observe(el); });
    }
  }

  // ── Countdown to next service (Saturday 6pm or Sunday 9:30am) ───
  var countdownEl = document.getElementById('countdown');
  if (countdownEl) {
    function getNextService() {
      var now = new Date();
      var day = now.getDay(); // 0=Sun, 6=Sat
      var target = new Date(now);

      // Colombia is UTC-5
      function colombiaToUTC(hours, minutes) {
        return { h: hours + 5, m: minutes }; // Colombia UTC-5 → add 5 for UTC
      }

      // Saturday 6:00 PM Colombia = 23:00 UTC
      // Sunday 9:30 AM Colombia = 14:30 UTC

      var saturday = { day: 6, hourUTC: 23, minUTC: 0 };
      var sunday = { day: 0, hourUTC: 14, minUTC: 30 };

      // Build target times
      function buildTarget(dayOfWeek, hourUTC, minUTC) {
        var d = new Date(now);
        var daysUntil = (dayOfWeek - d.getDay() + 7) % 7;
        if (daysUntil === 0) {
          // today: check if service already passed
          var nowUTC = d.getTime();
          var serviceToday = new Date(d);
          serviceToday.setUTCHours(hourUTC, minUTC, 0, 0);
          if (nowUTC >= serviceToday.getTime()) {
            daysUntil = 7; // next week
          }
        }
        d.setDate(d.getDate() + daysUntil);
        d.setUTCHours(hourUTC, minUTC, 0, 0);
        return d;
      }

      var nextSat = buildTarget(saturday.day, saturday.hourUTC, saturday.minUTC);
      var nextSun = buildTarget(sunday.day, sunday.hourUTC, sunday.minUTC);

      // Return the closest one
      return nextSat.getTime() < nextSun.getTime() ? nextSat : nextSun;
    }

    function pad(n) { return n < 10 ? '0' + n : '' + n; }

    function updateCountdown() {
      var now = new Date();
      var target = getNextService();
      var diff = target.getTime() - now.getTime();
      if (diff <= 0) {
        document.querySelectorAll('.countdown-value').forEach(function (el) {
          el.textContent = '00';
        });
        return;
      }
      var totalSec = Math.floor(diff / 1000);
      var days = Math.floor(totalSec / 86400);
      var hours = Math.floor((totalSec % 86400) / 3600);
      var mins = Math.floor((totalSec % 3600) / 60);
      var secs = totalSec % 60;

      document.querySelector('[data-unit="dias"]').textContent = pad(days);
      document.querySelector('[data-unit="horas"]').textContent = pad(hours);
      document.querySelector('[data-unit="minutos"]').textContent = pad(mins);
      document.querySelector('[data-unit="segundos"]').textContent = pad(secs);
    }

    updateCountdown();
    setInterval(updateCountdown, 1000);
  }
})();
