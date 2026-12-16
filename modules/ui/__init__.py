# -*- coding: utf-8 -*-
"""حزمة واجهة VEIO — عناصر وجسور منتقاة من main.py بتدرج مدقق."""
from .bridges import (_AgentJobCompletionBridge, _IntegrationTestBridge,
                      _ReminderDeliveryBridge, _SourcesVisibilityFilter,
                      bind as bind_bridges)
from .widgets import (ControlHud, HeroOrbButton, MessageInput, QuickCard,
                      StateBanner, bind, bound)
from .controls import (
    ActionButton, CopyableValue, DisclosureCard, EmptyState, ErrorState,
    FieldRow, FilterBar, IconActionButton, InfoCard, ListRow, LoadingState,
    MetricCard, ProgressMeter, ResponsiveGrid, SearchField, SectionHeader,
    SegmentedControl, ScrollableChipGroup, StatusBadge, ToggleChip,
)
from .action_bindings import ActionBinder, ActionBindingError, BindingRecord
from .interaction_core import (
    ActionDispatcher, ActionExecution, ActionPhase, ActionRegistry, ActionSpec,
    CancellationToken, DebouncedInvoker, GenerationGate, OperationLedger,
    TaskHandle, TaskProgress, UiTaskRunner,
)
from .overlays import (
    BusyOverlay, ConfirmDialog, ModalCoordinator, OverlayRegistry,
    ProgressDialog, ToastCard, ToastCenter, ToastLevel, ToastMessage,
)
from .navigation import (
    BreadcrumbBar, NavigationController, NavigationError, NavigationGroup,
    NavigationHistory, NavigationRailItem, NavigationRegistry, PageCache,
    PageCachePolicy, RouteBlockedError, RouteSpec, UnknownRouteError,
)
from .notifications import (
    Notification, NotificationCard, NotificationController, NotificationEvent,
    NotificationFilter, NotificationLevel, NotificationBellButton,
    NotificationCenterWidget, NotificationStore,
)
from .shortcuts import (
    ShortcutCaptureDialog, ShortcutConflict, ShortcutConflictError,
    ShortcutError, ShortcutProfile, ShortcutProfiles, ShortcutRegistry,
    ShortcutRow, ShortcutScope, ShortcutSettingsWidget, ShortcutSpec,
)
from .forms import (
    DynamicFormWidget, FieldValidator, FormController, FormDefinition,
    FormDialog, FormDraft, FormError, FormFieldSpec, FormKind,
    FormSectionSpec, FormWizard, FormWidgetFactory, VisibilityRule,
)
from .window_manager import (
    WindowError, WindowLimitError, WindowManager, WindowPermissionError,
    WindowRecord, WindowSpec, WindowStateStore,
)
from .page_state import (
    PageLoadController, PagePhase, PageSnapshot, PageStateEvent,
    PageStatePresenter, PageStateStore, PageStateWidget,
)
from .search import (
    SearchBatch, SearchController, SearchEngine, SearchError, SearchHistory,
    SearchProviderError, SearchProviderFailure, SearchProviderRegistry,
    SearchProviderSpec, SearchQuery, SearchResult, SearchResultRow,
    SearchResultsWidget,
)
from .runtime import UiInteractionRuntime, UiRuntimeClosedError
from .workspace import (
    WorkspaceController, WorkspaceError, WorkspaceHeader,
    WorkspaceLayoutState, WorkspaceLayoutStore, WorkspaceShell,
    WorkspaceSidebar, WorkspaceStatusBar, WorkspaceTab, WorkspaceTabBar,
    WorkspaceTabModel,
)

__all__ = ["ControlHud", "HeroOrbButton", "MessageInput", "QuickCard",
           "StateBanner", "bind", "bound", "ActionButton", "CopyableValue",
           "DisclosureCard", "EmptyState", "ErrorState", "FieldRow", "FilterBar",
           "IconActionButton", "InfoCard", "ListRow", "LoadingState", "MetricCard",
           "ProgressMeter", "ResponsiveGrid", "SearchField", "SectionHeader",
           "SegmentedControl", "ScrollableChipGroup", "StatusBadge", "ToggleChip",
           "ActionBinder", "ActionBindingError", "BindingRecord",
           "ActionDispatcher", "ActionExecution", "ActionPhase", "ActionRegistry",
           "ActionSpec", "CancellationToken", "DebouncedInvoker", "GenerationGate",
           "OperationLedger", "TaskHandle", "TaskProgress", "UiTaskRunner",
           "BusyOverlay", "ConfirmDialog", "ModalCoordinator", "OverlayRegistry",
           "ProgressDialog", "ToastCard", "ToastCenter", "ToastLevel", "ToastMessage",
           "BreadcrumbBar", "NavigationController", "NavigationError", "NavigationGroup",
           "NavigationHistory", "NavigationRailItem", "NavigationRegistry", "PageCache",
           "PageCachePolicy", "RouteBlockedError", "RouteSpec", "UnknownRouteError",
           "Notification", "NotificationCard", "NotificationController", "NotificationEvent",
           "NotificationFilter", "NotificationLevel", "NotificationBellButton",
           "NotificationCenterWidget", "NotificationStore",
           "ShortcutCaptureDialog", "ShortcutConflict", "ShortcutConflictError",
           "ShortcutError", "ShortcutProfile", "ShortcutProfiles", "ShortcutRegistry",
           "ShortcutRow", "ShortcutScope", "ShortcutSettingsWidget", "ShortcutSpec",
           "DynamicFormWidget", "FieldValidator", "FormController", "FormDefinition",
           "FormDialog", "FormDraft", "FormError", "FormFieldSpec", "FormKind",
           "FormSectionSpec", "FormWizard", "FormWidgetFactory", "VisibilityRule",
           "WindowError", "WindowLimitError", "WindowManager", "WindowPermissionError",
           "WindowRecord", "WindowSpec", "WindowStateStore",
           "PageLoadController", "PagePhase", "PageSnapshot", "PageStateEvent",
           "PageStatePresenter", "PageStateStore", "PageStateWidget",
           "SearchBatch", "SearchController", "SearchEngine", "SearchError", "SearchHistory",
           "SearchProviderError", "SearchProviderFailure", "SearchProviderRegistry",
           "SearchProviderSpec", "SearchQuery", "SearchResult", "SearchResultRow",
           "SearchResultsWidget",
           "UiInteractionRuntime", "UiRuntimeClosedError",
           "WorkspaceController", "WorkspaceError", "WorkspaceHeader",
           "WorkspaceLayoutState", "WorkspaceLayoutStore", "WorkspaceShell",
           "WorkspaceSidebar", "WorkspaceStatusBar", "WorkspaceTab",
           "WorkspaceTabBar", "WorkspaceTabModel",
           "_AgentJobCompletionBridge", "_IntegrationTestBridge",
           "_ReminderDeliveryBridge", "_SourcesVisibilityFilter",
           "bind_bridges"]
