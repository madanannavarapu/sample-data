<?php
/**
 * Plugin Name: NiaDat Compliance Engine
 * Description: Free GDPR/DPDP cookie consent + scanner + DSR for WooCommerce.
 * Version: 0.1.0
 * Requires at least: 6.0
 * Requires PHP: 7.4
 * WC requires at least: 8.0
 * WC tested up to: 9.0
 * License: GPLv2 or later
 * Text Domain: niadat-compliance
 */
defined('ABSPATH') || exit;

// ponytail: v1 free-only loader, no webhooks/billing; add webhook auto-register if installs justify it

define('NIADAT_WIDGET_BASE', 'https://niadat.com/widget/js/');

add_action('admin_menu', function () {
    add_options_page('NiaDat Compliance', 'NiaDat Compliance', 'manage_options', 'niadat-compliance', 'niadat_compliance_page');
});

add_action('admin_init', function () {
    register_setting('niadat_compliance', 'niadat_compliance_org_id', ['sanitize_callback' => 'sanitize_text_field']);
});

function niadat_compliance_page() {
    $org = esc_attr(get_option('niadat_compliance_org_id', ''));
    echo '<div class="wrap"><h1>NiaDat Compliance</h1><form method="post" action="options.php">';
    settings_fields('niadat_compliance');
    echo '<table class="form-table"><tr><th>Org ID</th><td><input name="niadat_compliance_org_id" value="' . $org . '" class="regular-text" placeholder="paste from niadat.com dashboard" /></td></tr></table>';
    submit_button();
    echo '</form>';
    if ($org) echo '<p>Embed: <code>&lt;script src="https://niadat.com/widget/js/' . $org . '" async&gt;&lt;/script&gt;</code></p><p><a href="https://niadat.com" target="_blank">Open niadat.com dashboard</a></p>';
    echo '</div>';
}

add_action('wp_footer', function () {
    $org = trim((string) get_option('niadat_compliance_org_id', ''));
    if ($org === '') return;
    echo '<script src="' . esc_url(NIADAT_WIDGET_BASE . $org) . '" async></script>' . "\n";
});
