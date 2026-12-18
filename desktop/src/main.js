// Fonts ship inside the build, so the app works without internet access.
import '@fontsource-variable/vazirmatn';
import '@fontsource/ibm-plex-mono/400.css';
import '@fontsource/ibm-plex-mono/500.css';
import './styles/base.css';

import { mount } from 'svelte';
import App from './App.svelte';

mount(App, { target: document.getElementById('app') });
