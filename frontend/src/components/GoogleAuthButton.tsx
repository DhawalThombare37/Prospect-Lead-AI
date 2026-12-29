interface Props {
  loading: boolean;
  onClick: () => void;
}

export function GoogleAuthButton({ loading, onClick }: Props) {
  return (
    <div className="mt-5">
      <div className="relative mb-5">
        <div className="absolute inset-0 flex items-center" aria-hidden="true">
          <div className="w-full border-t border-slate-200" />
        </div>
        <div className="relative flex justify-center">
          <span className="bg-white px-3 text-xs text-slate-400">or continue with</span>
        </div>
      </div>
      <button
        type="button"
        disabled={loading}
        onClick={onClick}
        className="inline-flex min-h-11 w-full items-center justify-center gap-3 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
      >
        <span
          aria-hidden="true"
          className="flex h-5 w-5 items-center justify-center rounded-full border border-slate-200 text-xs font-bold text-indigo-600"
        >
          G
        </span>
        {loading ? 'Connecting to Google...' : 'Continue with Google'}
      </button>
    </div>
  );
}
