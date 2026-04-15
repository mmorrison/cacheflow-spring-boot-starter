document.addEventListener('DOMContentLoaded', () => {
    // Analytics Helper
    const trackAnalyticsEvent = (eventName, properties = {}) => {
        console.log(`[Analytics] ${eventName}`, properties);
        
        // Map event names to categories for the internal API
        const categoryMap = {
            'PAGE_VIEW': 'ACQUISITION',
            'ONBOARDING_STARTED': 'CONVERSION',
            'SIGNUP_COMPLETED': 'CONVERSION',
            'CONTENT_CLICK': 'ENGAGEMENT',
            'CONTENT_VOTE': 'ENGAGEMENT',
            'CONTENT_SAVE': 'ENGAGEMENT',
            'CREATOR_FOLLOW': 'ENGAGEMENT',
            'SUBMISSION_INITIATED': 'CONTRIBUTION',
            'SUBMISSION_SUCCESS': 'CONTRIBUTION',
            'DIGEST_OPT_IN': 'RETENTION',
            'DIGEST_CLICK': 'RETENTION'
        };

        const eventUpper = eventName.toUpperCase();
        const category = categoryMap[eventUpper] || 'ENGAGEMENT';

        // 1. PostHog
        if (window.posthog) {
            posthog.capture(eventName, properties);
        }

        // 2. GA4
        if (window.gtag) {
            gtag('event', eventName, properties);
        }

        // 3. Internal Analytics API (Async)
        const payload = {
            eventName: eventUpper,
            category: category,
            userId: properties.userId || null,
            sessionId: properties.sessionId || null,
            url: properties.url || window.location.href,
            referrer: properties.referrer || document.referrer,
            utmSource: properties.utmSource || null,
            utmMedium: properties.utmMedium || null,
            utmCampaign: properties.utmCampaign || null,
            utmContent: properties.utmContent || null,
            utmTerm: properties.utmTerm || null,
            properties: {}
        };

        // Move other properties to the properties map
        const topLevelFields = ['userId', 'sessionId', 'url', 'referrer', 'utmSource', 'utmMedium', 'utmCampaign', 'utmContent', 'utmTerm'];
        Object.keys(properties).forEach(key => {
            if (topLevelFields.includes(key)) {
                payload[key] = properties[key];
            } else {
                payload.properties[key] = String(properties[key]);
            }
        });

        fetch('/api/analytics/events', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        }).catch(err => console.error('Internal analytics failed:', err));
    };

    // Track Page View (Initial)
    trackAnalyticsEvent('page_view', {
        url: window.location.href,
        referrer: document.referrer,
        path: window.location.pathname
    });

    // Smooth scroll for nav links and track onboarding_started
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = this.getAttribute('href');
            
            // Track onboarding start for specific sections
            if (['#join', '#features', '#community'].includes(target)) {
                trackAnalyticsEvent('onboarding_started', {
                    location: 'nav',
                    target: target
                });
            }

            document.querySelector(target).scrollIntoView({
                behavior: 'smooth'
            });
        });
    });

    // Track CTA button clicks
    document.querySelectorAll('.cta-group a, .nav-links .btn').forEach(btn => {
        btn.addEventListener('click', function() {
            trackAnalyticsEvent('onboarding_started', {
                location: 'hero',
                text: this.textContent.trim(),
                href: this.getAttribute('href')
            });
        });
    });

    // Form submission simulation and track signup_completed
    const signupForm = document.querySelector('.signup-form');
    if (signupForm) {
        signupForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const emailInput = signupForm.querySelector('input');
            const email = emailInput.value;
            const originalContent = signupForm.innerHTML;
            
            // Track Event
            trackAnalyticsEvent('signup_completed', {
                method: 'email',
                email_domain: email.split('@')[1]
            });

            signupForm.innerHTML = `<p style="color: var(--primary); font-weight: 700;">Thanks! We've added ${email} to the rift waitlist.</p>`;
            
            setTimeout(() => {
                signupForm.innerHTML = originalContent;
                // Re-attach if needed in real app
            }, 5000);
        });
    }

    // Theme toggle setup (UX tweak)
    const themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        // Initialize label based on current state
        const isDark = document.body.classList.contains('dark-theme');
        themeToggle.textContent = isDark ? 'Light Theme' : 'Dark Theme';
        themeToggle.addEventListener('click', () => {
            document.body.classList.toggle('dark-theme');
            const nowDark = document.body.classList.contains('dark-theme');
            themeToggle.textContent = nowDark ? 'Light Theme' : 'Dark Theme';
        });
    }

    // Scroll reveal effect
    const observerOptions = {
        threshold: 0.1
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, observerOptions);

    document.querySelectorAll('.card, .section-header, .join-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = 'all 0.6s ease-out';
        observer.observe(el);
    });
});
