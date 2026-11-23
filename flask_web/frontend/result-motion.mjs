import {attachHomeMotion} from './home-motion.mjs';

// One event-driven controller per result. No data, score, timers or scan behavior.
export function attachResultMotion(root, options={}) {
    const button=root.querySelector('[data-result-motion-toggle]');
    const label=button?.querySelector('[data-result-motion-label]');
    const control=attachHomeMotion(root,{...options,heroSelector:options.heroSelector||'.verdict-scene',onChange:state=>{
        if(button) {
            button.hidden=!state.supported||state.reduced;
            button.setAttribute('aria-pressed',String(state.paused));
            const text=state.paused?button.dataset.resumeLabel:button.dataset.pauseLabel;
            button.setAttribute('aria-label',text);
            if(label)label.textContent=text;
        }
        options.onChange?.(state);
    }});
    const toggle=()=>control.toggle();
    button?.addEventListener('click',toggle);
    return {dispose(){button?.removeEventListener('click',toggle);control.dispose();if(button)button.hidden=true;}};
}
