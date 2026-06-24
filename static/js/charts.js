// Global Chart.js defaults for dark theme
// Charts are initialized inline in each template
// This file sets up global defaults

if (typeof Chart !== 'undefined') {
    Chart.defaults.color = '#7c829a';
    Chart.defaults.borderColor = 'rgba(255,255,255,0.07)';
    Chart.defaults.font.family = "'DM Sans', sans-serif";
    Chart.defaults.font.size = 12;

    Chart.defaults.plugins.tooltip.backgroundColor = '#1a1e2a';
    Chart.defaults.plugins.tooltip.borderColor = 'rgba(255,255,255,0.1)';
    Chart.defaults.plugins.tooltip.borderWidth = 1;
    Chart.defaults.plugins.tooltip.padding = 10;
    Chart.defaults.plugins.tooltip.titleColor = '#e8eaf0';
    Chart.defaults.plugins.tooltip.bodyColor = '#7c829a';
}
