document.addEventListener('DOMContentLoaded', () => {
    // Smooth scroll for nav links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            document.querySelector(this.getAttribute('href')).scrollIntoView({
                behavior: 'smooth'
            });
        });
    });

    // Form submission simulation
    const signupForm = document.querySelector('.signup-form');
    if (signupForm) {
        signupForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const email = signupForm.querySelector('input').value;
            const originalContent = signupForm.innerHTML;
            
            signupForm.innerHTML = `<p style="color: var(--primary); font-weight: 700;">Thanks! We've added ${email} to the rift waitlist.</p>`;
            
            setTimeout(() => {
                signupForm.innerHTML = originalContent;
                // Re-attach event listener if we reset
                // signupForm.addEventListener('submit', ...);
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
