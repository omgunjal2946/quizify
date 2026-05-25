/* static/js/anti_cheat.js */
document.addEventListener('DOMContentLoaded', () => {
    // Disable right-click context menu
    document.addEventListener('contextmenu', event => {
        event.preventDefault();
        alert('Right-click is disabled during the quiz.');
    });

    // Disable copy and paste
    document.addEventListener('copy', event => {
        event.preventDefault();
        alert('Copying is disabled during the quiz.');
    });

    document.addEventListener('paste', event => {
        event.preventDefault();
        alert('Pasting is disabled during the quiz.');
    });

    // Detect Tab Switching or leaving the page
    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'hidden') {
            const form = document.getElementById('quizForm');
            if(form) {
                alert('You switched tabs or left the window. Your quiz is being auto-submitted.');
                form.submit();
            }
        }
    });

    // Detect browser back/forward buttons when leaving the page
    window.addEventListener('pagehide', (event) => {
        const form = document.getElementById('quizForm');
        if(form && !form.dataset.submitted) {
            form.submit(); // Try to auto-submit if leaving page
        }
    });
});

