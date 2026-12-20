import type { ActiveTab } from '../types/clinical';

interface HeaderProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  onNewPatient: () => void;
}

const TABS: Array<{ id: ActiveTab; label: string }> = [
  { id: 'diagnosis', label: 'Диагностика пациента' },
  { id: 'analytics', label: 'Аналитика и сравнение моделей' },
  { id: 'history', label: 'История приемов' },
];

export function Header({ activeTab, onSelectTab, onNewPatient }: HeaderProps) {
  return (
    <header className="bg-white border-b border-slate-200 md:sticky md:top-0 z-30">
      <div className="max-w-[1320px] mx-auto px-4 sm:px-6 py-3 flex flex-wrap md:flex-nowrap items-center justify-between gap-4 md:gap-8">
        <a
          href="/"
          className="font-display text-lg font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0 hover:text-blue-700 transition-colors"
        >
          НевроДиагност
        </a>

        <nav
          role="tablist"
          aria-label="Разделы системы"
          className="order-3 md:order-2 w-full md:w-auto flex flex-wrap md:flex-nowrap items-center gap-x-6 gap-y-2 border-t md:border-t-0 border-slate-200 pt-2 md:pt-0"
        >
          {TABS.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                id={`tab-btn-${tab.id}`}
                aria-selected={isActive}
                aria-controls={`panel-${tab.id}`}
                onClick={() => onSelectTab(tab.id)}
                className={`py-1.5 text-sm whitespace-nowrap shrink-0 border-b-2 transition-colors cursor-pointer ${
                  isActive
                    ? 'border-blue-700 text-blue-700 font-semibold'
                    : 'border-transparent text-slate-600 hover:text-slate-900 font-medium'
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </nav>

        <div className="order-2 md:order-3 shrink-0">
          <button
            type="button"
            id="btn-new-patient"
            onClick={onNewPatient}
            className="px-3.5 py-1.5 text-sm font-medium text-slate-900 bg-white border border-slate-300 rounded-lg hover:bg-slate-100 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
          >
            Новый прием
          </button>
        </div>
      </div>
    </header>
  );
}
