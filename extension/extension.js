import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const SCHEMA_ID = 'io.github.syaaikoo.AnimTune';

/**
 * AnimTune applies the shared GSettings values to GNOME Shell's
 * St.Settings / ShellGlobal objects.  GSettings is the IPC layer: the
 * CLI and GTK app write the same keys, and the extension reacts live.
 */
export default class AnimTuneExtension extends Extension {
    enable() {
        this._settings = this.getSettings(SCHEMA_ID);

        this._factorChangedId = this._settings.connect(
            'changed::slowdown-factor',
            () => this._applyFactor());
        this._forceChangedId = this._settings.connect(
            'changed::force-animations',
            () => this._applyForce());

        this._applyFactor();
        this._applyForce();
    }

    disable() {
        if (this._settings) {
            this._settings.disconnect(this._factorChangedId);
            this._settings.disconnect(this._forceChangedId);
            this._settings = null;
        }

        // Do not leave the shell in a slowed-down state when the extension
        // is disabled or reloaded.
        St.Settings.get().slow_down_factor = 1.0;
        if (global.find_property('force-animations'))
            global.force_animations = false;
    }

    _applyFactor() {
        const factor = this._settings.get_double('slowdown-factor');
        St.Settings.get().slow_down_factor = factor;
    }

    _applyForce() {
        const force = this._settings.get_boolean('force-animations');

        if (global.find_property('force-animations')) {
            global.force_animations = force;
            return;
        }

        // Fallback for older GNOME Shell versions without the property.
        if (force)
            St.Settings.get().uninhibit_animations();
    }
}
