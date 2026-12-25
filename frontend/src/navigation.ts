import { useEffect } from 'react';

const drafts = new Set<symbol>();

export function confirmLeavingDraft() {
  return drafts.size === 0 || window.confirm('Leave this screen and discard your unsaved changes?');
}

export function useUnsavedDraft(dirty: boolean) {
  useEffect(() => {
    if (!dirty) return;
    const id = Symbol();
    drafts.add(id);
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = ''; };
    window.addEventListener('beforeunload', warn);
    return () => { drafts.delete(id); window.removeEventListener('beforeunload', warn); };
  }, [dirty]);
}
