import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import Gtk from 'gi://Gtk';

import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

export default class AnimTunePreferences extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const settings = this.getSettings();

        const page = new Adw.PreferencesPage();
        const group = new Adw.PreferencesGroup({
            title: 'Animation speed',
            description: '1.0 is normal. Values above 1 make shell animations slower.',
        });
        page.add(group);

        const adjustment = new Gtk.Adjustment({
            lower: 0.1,
            upper: 50.0,
            step_increment: 0.5,
            page_increment: 5.0,
            value: settings.get_double('slowdown-factor'),
        });
        const factorRow = new Adw.SpinRow({
            title: 'Slowdown factor',
            subtitle: 'Try 7–10 on software rendering for smooth slow motion.',
            adjustment,
            digits: 1,
            numeric: true,
        });
        settings.bind(
            'slowdown-factor',
            adjustment,
            'value',
            Gio.SettingsBindFlags.DEFAULT);
        group.add(factorRow);

        const forceRow = new Adw.SwitchRow({
            title: 'Force animations',
            subtitle: 'Keep animations enabled when GNOME detects software rendering.',
        });
        settings.bind(
            'force-animations',
            forceRow,
            'active',
            Gio.SettingsBindFlags.DEFAULT);
        group.add(forceRow);

        window.add(page);
    }
}
