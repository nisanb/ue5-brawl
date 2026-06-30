// Games by Hyper 2026.

#include "SHyperAIStudioQuickActionWindow.h"

#include "HAL/PlatformApplicationMisc.h"
#include "Misc/Paths.h"
#include "STerminal.h"
#include "Styling/AppStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SComboBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SScrollBar.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "SHyperAIStudioQuickActionWindow"

namespace HyperAIStudio::QuickAction
{
	FSlateColor GoodColor()
	{
		return FSlateColor(FLinearColor(0.18f, 0.68f, 0.38f));
	}

	FSlateColor WarningColor()
	{
		return FSlateColor(FLinearColor(0.93f, 0.62f, 0.18f));
	}

	FSlateColor ErrorColor()
	{
		return FSlateColor(FLinearColor(0.92f, 0.24f, 0.24f));
	}

	FSlateColor MutedColor()
	{
		return FSlateColor(FLinearColor(0.62f, 0.66f, 0.70f));
	}

	FText InitialReadyMessage()
	{
		return LOCTEXT("InitialReadyMessage", "Type directly in the embedded agent terminal. Copy Prompt is only for manual handoff/context fallback.");
	}

	FText InitialSetupMessage()
	{
		return LOCTEXT("InitialSetupMessage", "Setup is incomplete. Open Setup before using Chat / Terminal.");
	}

	FText RefreshingMessage()
	{
		return LOCTEXT("RefreshingMessage", "Refreshing HyperAIStudio readiness...");
	}

	FText MessageForStatus(const FHyperAIStudioStatus& InStatus)
	{
		return InStatus.IsReady()
			? InitialReadyMessage()
			: InitialSetupMessage();
	}

	bool IsDefaultStatusMessage(const FText& Message)
	{
		const FString Current = Message.ToString();
		return Current == InitialReadyMessage().ToString()
			|| Current == InitialSetupMessage().ToString()
			|| Current == RefreshingMessage().ToString();
	}

	struct FAgentRoute
	{
		FString Name;
		FString PrerequisiteId;
		FString ConfigPath;
		FString LaunchCommand;
	};

	struct FVisibleTerminalCommand
	{
		FString Command;
		FString Label;
	};

	TArray<FVisibleTerminalCommand>& QueuedVisibleTerminalCommands()
	{
		static TArray<FVisibleTerminalCommand> Commands;
		return Commands;
	}

	TWeakPtr<SHyperAIStudioQuickActionWindow>& ActiveQuickActionWindow()
	{
		static TWeakPtr<SHyperAIStudioQuickActionWindow> Window;
		return Window;
	}

	const TArray<FAgentRoute>& BuiltInAgentRoutes()
	{
		static const TArray<FAgentRoute> Routes = {
			{ TEXT("Codex"), TEXT("codex"), TEXT(".codex/config.toml"), TEXT("codex") },
			{ TEXT("Claude Code"), TEXT("claude"), TEXT(".mcp.json"), TEXT("claude") },
			{ TEXT("Gemini"), TEXT("gemini"), TEXT(".gemini/settings.json"), TEXT("gemini") }
		};
		return Routes;
	}

	FString EscapeForCmdEcho(FString Value)
	{
		Value.ReplaceInline(TEXT("&"), TEXT("^&"));
		Value.ReplaceInline(TEXT("|"), TEXT("^|"));
		Value.ReplaceInline(TEXT("<"), TEXT("^<"));
		Value.ReplaceInline(TEXT(">"), TEXT("^>"));
		return Value;
	}

	FString NoUsableAgentsLabel()
	{
		return TEXT("No usable agents");
	}

	bool IsPrerequisiteAvailable(const TArray<FHyperAIStudioPrerequisiteStatus>& Prerequisites, const FString& Id)
	{
		const FHyperAIStudioPrerequisiteStatus* Match = Prerequisites.FindByPredicate([&Id](const FHyperAIStudioPrerequisiteStatus& Entry)
		{
			return Entry.Id == Id;
		});
		return Match && Match->bAvailable;
	}

	const FAgentRoute* FindBuiltInRoute(const FString& AgentName)
	{
		return BuiltInAgentRoutes().FindByPredicate([&AgentName](const FAgentRoute& Route)
		{
			return Route.Name.Equals(AgentName, ESearchCase::IgnoreCase);
		});
	}
}

void SHyperAIStudioQuickActionWindow::Construct(const FArguments& InArgs)
{
	OnOpenWorkbench = InArgs._OnOpenWorkbench;
	Service = MakeShared<FHyperAIStudioService>();
	Status = Service->GetStatusSync();
	LastMessage = HyperAIStudio::QuickAction::MessageForStatus(Status);
	RefreshAgentOptions();
	ResetTranscript();
	SAssignNew(TerminalScrollBar, SScrollBar)
		.Orientation(Orient_Vertical)
		.AlwaysShowScrollbar(true)
		.Thickness(FVector2D(6.0f, 6.0f));

	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(FAppStyle::GetBrush(TEXT("ToolPanel.GroupBorder")))
		.Padding(12.0f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				BuildHeader()
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.0f, 10.0f, 0.0f, 0.0f)
			[
				BuildStatusLine()
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.0f, 10.0f, 0.0f, 0.0f)
			[
				BuildAgentActions()
			]
			+ SVerticalBox::Slot()
			.FillHeight(1.0f)
			.Padding(0.0f, 10.0f, 0.0f, 0.0f)
			[
				SNew(SBorder)
				.BorderImage(FAppStyle::GetBrush(TEXT("Brushes.Recessed")))
				.Padding(10.0f)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(STextBlock)
						.Text(LOCTEXT("MessageLabel", "Terminal"))
						.ColorAndOpacity(HyperAIStudio::QuickAction::MutedColor())
					]
					+ SVerticalBox::Slot()
					.FillHeight(1.0f)
					.Padding(0.0f, 6.0f, 0.0f, 0.0f)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						[
							SAssignNew(TerminalHost, SBox)
							[
								BuildTerminalSessionWidget()
							]
						]
						+ SHorizontalBox::Slot()
						.AutoWidth()
						[
							TerminalScrollBar.ToSharedRef()
						]
					]
				]
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.0f, 8.0f, 0.0f, 0.0f)
			[
				SNew(STextBlock)
				.Text_Lambda([this]() { return LastMessage; })
				.AutoWrapText(true)
				.ColorAndOpacity(HyperAIStudio::QuickAction::MutedColor())
			]
		]
	];

	HyperAIStudio::QuickAction::ActiveQuickActionWindow() = StaticCastSharedRef<SHyperAIStudioQuickActionWindow>(AsShared());
	if (HyperAIStudio::QuickAction::QueuedVisibleTerminalCommands().Num() > 0)
	{
		bTerminalStartupPaused = true;
		bTerminalStartupSent = false;
		ActiveTerminalAgentName.Reset();
	}
	RegisterActiveTimer(0.15f, FWidgetActiveTimerDelegate::CreateSP(this, &SHyperAIStudioQuickActionWindow::RunDeferredRefresh));
	RegisterActiveTimer(0.35f, FWidgetActiveTimerDelegate::CreateSP(this, &SHyperAIStudioQuickActionWindow::RunDeferredTerminalStartup));
	RegisterActiveTimer(0.25f, FWidgetActiveTimerDelegate::CreateSP(this, &SHyperAIStudioQuickActionWindow::RunQueuedVisibleTerminalCommandPoll));
}

bool SHyperAIStudioQuickActionWindow::IsActiveOrSelectedAgent(const FString& AgentName) const
{
	const FString TrimmedAgentName = AgentName.TrimStartAndEnd();
	if (TrimmedAgentName.IsEmpty())
	{
		return false;
	}

	const FString ActiveAgent = ActiveTerminalAgentName.IsEmpty() ? GetSelectedAgentName() : ActiveTerminalAgentName;
	return ActiveAgent.Equals(TrimmedAgentName, ESearchCase::IgnoreCase);
}

void SHyperAIStudioQuickActionWindow::SelectAgentByName(const FString& AgentName)
{
	const FString TrimmedAgentName = AgentName.TrimStartAndEnd();
	if (TrimmedAgentName.IsEmpty())
	{
		return;
	}

	RefreshAgentOptions();
	for (const TSharedPtr<FString>& Agent : AgentOptions)
	{
		if (Agent.IsValid() && Agent->Equals(TrimmedAgentName, ESearchCase::IgnoreCase))
		{
			SelectedAgent = Agent;
			if (AgentComboBox.IsValid())
			{
				AgentComboBox->SetSelectedItem(SelectedAgent);
			}
			ResetTranscript();
			QueueTerminalStartup(true, true);
			return;
		}
	}
}

void SHyperAIStudioQuickActionWindow::RunVisibleTerminalCommand(const FString& Command, const FString& Label)
{
	const FString TrimmedCommand = Command.TrimStartAndEnd();
	if (TrimmedCommand.IsEmpty())
	{
		return;
	}

	const FString TrimmedLabel = Label.TrimStartAndEnd();
	const FString RawStoppedAgentName = ActiveTerminalAgentName.IsEmpty() ? GetSelectedAgentName() : ActiveTerminalAgentName;
	const FString StoppedAgentName = RawStoppedAgentName.IsEmpty() ? FString(TEXT("embedded terminal")) : RawStoppedAgentName;
	const bool bHadActiveAgentTerminal = bTerminalStartupSent || !ActiveTerminalAgentName.IsEmpty();
	PendingVisibleTerminalCommand = TrimmedCommand;
	PendingVisibleTerminalLabel = TrimmedLabel.IsEmpty() ? FString(TEXT("HyperAIStudio command")) : TrimmedLabel;
	bVisibleTerminalCommandPending = true;
	bTerminalStartupPaused = true;
	bTerminalStartupSent = false;
	ActiveTerminalAgentName.Reset();
	RecreateTerminalSession();

	LastMessage = FText::FromString(FString::Printf(
		TEXT("%s opened in the embedded terminal after resetting any active agent session. Review the visible output, then return to HyperAIStudio and click Verify."),
		*PendingVisibleTerminalLabel));
	ResetTranscript();
	if (bHadActiveAgentTerminal)
	{
		AddTranscriptLine(FString::Printf(TEXT("Stopped active embedded agent terminal: %s"), *StoppedAgentName));
	}
	AddTranscriptLine(FString::Printf(TEXT("Visible terminal command queued: %s"), *PendingVisibleTerminalLabel));
	RegisterActiveTimer(0.15f, FWidgetActiveTimerDelegate::CreateSP(this, &SHyperAIStudioQuickActionWindow::RunDeferredVisibleTerminalCommand));
}

void SHyperAIStudioQuickActionWindow::EnqueueVisibleTerminalCommand(const FString& Command, const FString& Label)
{
	const FString TrimmedCommand = Command.TrimStartAndEnd();
	if (TrimmedCommand.IsEmpty())
	{
		return;
	}

	if (const TSharedPtr<SHyperAIStudioQuickActionWindow> ActiveWindow = HyperAIStudio::QuickAction::ActiveQuickActionWindow().Pin())
	{
		ActiveWindow->RunVisibleTerminalCommand(TrimmedCommand, Label);
		return;
	}

	HyperAIStudio::QuickAction::QueuedVisibleTerminalCommands().Add({ TrimmedCommand, Label.TrimStartAndEnd() });
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildTerminalSessionWidget()
{
	TSharedRef<STerminal> NewTerminal = SNew(STerminal)
		.ExternalScrollbar(TerminalScrollBar);
	TerminalWidget = NewTerminal;
	return NewTerminal;
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildHeader()
{
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.FillWidth(1.0f)
		.VAlign(VAlign_Center)
		[
			SNew(STextBlock)
			.Text(LOCTEXT("HeaderTitle", "HyperAI Chat"))
			.TextStyle(&FAppStyle::Get().GetWidgetStyle<FTextBlockStyle>(TEXT("DetailsView.CategoryTextStyle")))
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(8.0f, 0.0f, 0.0f, 0.0f)
		[
			SNew(SBorder)
			.BorderImage(FAppStyle::GetBrush(TEXT("Brushes.Recessed")))
			.Padding(FMargin(8.0f, 3.0f))
			[
				SNew(STextBlock)
				.Text(this, &SHyperAIStudioQuickActionWindow::GetReadinessText)
				.ColorAndOpacity(this, &SHyperAIStudioQuickActionWindow::GetReadinessColor)
			]
		];
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildStatusLine()
{
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			SNew(STextBlock)
			.Text(this, &SHyperAIStudioQuickActionWindow::GetNextActionText)
			.AutoWrapText(true)
			.ColorAndOpacity(this, &SHyperAIStudioQuickActionWindow::GetReadinessColor)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 4.0f, 0.0f, 0.0f)
		[
			SNew(STextBlock)
			.Text_Lambda([this]()
			{
				return FText::FromString(FString::Printf(TEXT("Endpoint: %s"), *Status.Endpoint));
			})
			.AutoWrapText(true)
			.ColorAndOpacity(HyperAIStudio::QuickAction::MutedColor())
		];
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildContextChipsPanel()
{
	return SNew(SBorder)
		.BorderImage(FAppStyle::GetBrush(TEXT("Brushes.Recessed")))
		.Padding(8.0f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.AutoHeight()
			[
				SNew(STextBlock)
				.Text(LOCTEXT("ContextChipsTitle", "Current Context"))
				.ColorAndOpacity(HyperAIStudio::QuickAction::MutedColor())
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.0f, 6.0f, 0.0f, 0.0f)
			[
				SNew(SWrapBox)
				+ SWrapBox::Slot()
				.Padding(0.0f, 0.0f, 8.0f, 8.0f)
				[
					BuildContextChip(
						LOCTEXT("ContextActorsLabel", "Actors"),
						[this]()
						{
							return FText::AsNumber(Service->GetCurrentContextSnapshot().SelectedActorCount);
						},
						[this]()
						{
							return Service->GetCurrentContextSnapshot().SelectedActorCount > 0 ? HyperAIStudio::QuickAction::GoodColor() : HyperAIStudio::QuickAction::MutedColor();
						},
						LOCTEXT("ContextActorsTooltip", "Selected level actors that will be included in a context pack."))
				]
				+ SWrapBox::Slot()
				.Padding(0.0f, 0.0f, 8.0f, 8.0f)
				[
					BuildContextChip(
						LOCTEXT("ContextAssetsLabel", "Assets"),
						[this]()
						{
							return FText::AsNumber(Service->GetCurrentContextSnapshot().SelectedAssetCount);
						},
						[this]()
						{
							return Service->GetCurrentContextSnapshot().SelectedAssetCount > 0 ? HyperAIStudio::QuickAction::GoodColor() : HyperAIStudio::QuickAction::MutedColor();
						},
						LOCTEXT("ContextAssetsTooltip", "Selected Content Browser assets that will be included in a context pack."))
				]
				+ SWrapBox::Slot()
				.Padding(0.0f, 0.0f, 8.0f, 8.0f)
				[
					BuildContextChip(
						LOCTEXT("ContextBlueprintLabel", "Blueprint Nodes"),
						[this]()
						{
							const FHyperAIStudioContextSnapshot Snapshot = Service->GetCurrentContextSnapshot();
							return Snapshot.SelectedBlueprintNodeCount > 0
								? FText::AsNumber(Snapshot.SelectedBlueprintNodeCount)
								: LOCTEXT("ContextBlueprintMenuValue", "Graph menu");
						},
						[this]()
						{
							return Service->GetCurrentContextSnapshot().SelectedBlueprintNodeCount > 0 ? HyperAIStudio::QuickAction::GoodColor() : HyperAIStudio::QuickAction::WarningColor();
						},
						LOCTEXT("ContextBlueprintTooltip", "Blueprint node context is captured from the Blueprint graph right-click menu."))
				]
				+ SWrapBox::Slot()
				.Padding(0.0f, 0.0f, 8.0f, 8.0f)
				[
					BuildContextChip(
						LOCTEXT("ContextMapLabel", "Map"),
						[this]()
						{
							return FText::FromString(Service->GetCurrentContextSnapshot().CurrentMap);
						},
						[]()
						{
							return HyperAIStudio::QuickAction::MutedColor();
						},
						LOCTEXT("ContextMapTooltip", "Current editor map recorded in generated context packs."))
				]
				+ SWrapBox::Slot()
				.Padding(0.0f, 0.0f, 8.0f, 8.0f)
				[
					BuildContextChip(
						LOCTEXT("ContextProjectRootLabel", "Project Root"),
						[this]()
						{
							return FText::FromString(FPaths::GetBaseFilename(FPaths::GetProjectFilePath()));
						},
						[]()
						{
							return HyperAIStudio::QuickAction::MutedColor();
						},
						LOCTEXT("ContextProjectRootTooltip", "External agents must be launched from this project root so generated config and rules load."))
				]
			]
		];
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildContextChip(const FText& Label, TFunction<FText()> ValueGetter, TFunction<FSlateColor()> ColorGetter, const FText& ToolTip) const
{
	return SNew(SBorder)
		.BorderImage(FAppStyle::GetBrush(TEXT("ToolPanel.GroupBorder")))
		.Padding(FMargin(8.0f, 4.0f))
		.ToolTipText(ToolTip)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				SNew(STextBlock)
				.Text(Label)
				.ColorAndOpacity(HyperAIStudio::QuickAction::MutedColor())
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			.Padding(6.0f, 0.0f, 0.0f, 0.0f)
			[
				SNew(STextBlock)
				.Text_Lambda([ValueGetter]() { return ValueGetter(); })
				.ColorAndOpacity_Lambda([ColorGetter]() { return ColorGetter(); })
			]
		];
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildExamplePrompts()
{
	return SNew(SWrapBox)
		+ SWrapBox::Slot()
		.Padding(0.0f, 0.0f, 8.0f, 6.0f)
		[
			SNew(STextBlock)
			.Text(LOCTEXT("ExamplesLabel", "Examples"))
			.ColorAndOpacity(HyperAIStudio::QuickAction::MutedColor())
		]
		+ SWrapBox::Slot()
		.Padding(0.0f, 0.0f, 8.0f, 6.0f)
		[
			BuildButton(
				LOCTEXT("ExampleLevel", "Inspect current level"),
				LOCTEXT("ExampleLevelTooltip", "Load a safe level-inspection intent."),
				FOnClicked::CreateSP(this, &SHyperAIStudioQuickActionWindow::OnUseExamplePromptClicked, FString(TEXT("Inspect the current level through Unreal MCP. Summarize selected actors, scene structure, and safe next edit options. Do not modify assets yet."))))
		]
		+ SWrapBox::Slot()
		.Padding(0.0f, 0.0f, 8.0f, 6.0f)
		[
			BuildButton(
				LOCTEXT("ExampleSelection", "Use selected assets"),
				LOCTEXT("ExampleSelectionTooltip", "Load a selected-assets handoff intent."),
				FOnClicked::CreateSP(this, &SHyperAIStudioQuickActionWindow::OnUseExamplePromptClicked, FString(TEXT("Use the selected Content Browser assets as context. Identify what they are, how they are referenced, and one safe improvement path before making changes."))))
		]
		+ SWrapBox::Slot()
		.Padding(0.0f, 0.0f, 8.0f, 6.0f)
		[
			BuildButton(
				LOCTEXT("ExampleBlueprint", "Explain Blueprint nodes"),
				LOCTEXT("ExampleBlueprintTooltip", "Load a selected Blueprint node explanation intent."),
				FOnClicked::CreateSP(this, &SHyperAIStudioQuickActionWindow::OnUseExamplePromptClicked, FString(TEXT("Explain the selected Blueprint nodes using the context pack. Describe execution flow, data flow, side effects, and risky assumptions. Do not modify the Blueprint."))))
		];
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildAgentActions()
{
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(0.0f, 0.0f, 8.0f, 0.0f)
		[
			BuildAgentSelector()
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(0.0f, 0.0f, 8.0f, 0.0f)
		[
			SNew(SButton)
			.Text(LOCTEXT("ChatModeTerminal", "Mode: Terminal"))
			.IsEnabled(false)
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(0.0f, 0.0f, 8.0f, 0.0f)
		[
			SNew(SButton)
			.Text(LOCTEXT("ChatContextManual", "Context: Manual"))
			.ToolTipText(LOCTEXT("ChatContextManualTooltip", "Context is manual by default. Use context-menu actions when you want selected Unreal context attached."))
		]
		+ SHorizontalBox::Slot()
		.FillWidth(1.0f)
		[
			SNew(SBox)
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(0.0f, 0.0f, 8.0f, 0.0f)
		[
			SNew(SButton)
			.Text(LOCTEXT("CopyPrompt", "Copy Prompt"))
			.IsEnabled_Lambda([this]() { return Status.IsReady() && HasUsableSelectedAgent(); })
			.OnClicked_Lambda([this]() { return OnPreparePromptClicked(GetSelectedAgentName()); })
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(0.0f, 0.0f, 8.0f, 0.0f)
		[
			SNew(SButton)
			.Text_Lambda([this]()
			{
				return bTerminalStartupPaused ? LOCTEXT("StartAgent", "Start Agent") : LOCTEXT("StopAgent", "Stop Agent");
			})
			.ToolTipText_Lambda([this]()
			{
				return bTerminalStartupPaused
					? LOCTEXT("StartAgentTooltip", "Start the selected agent in a fresh embedded terminal session.")
					: LOCTEXT("StopAgentTooltip", "Stop the current embedded agent terminal session without changing the selected agent.");
			})
			.IsEnabled_Lambda([this]()
			{
				return TerminalWidget.IsValid() && (HasUsableSelectedAgent() || !ActiveTerminalAgentName.IsEmpty());
			})
			.OnClicked(this, &SHyperAIStudioQuickActionWindow::OnToggleTerminalAgentClicked)
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		[
			SNew(SButton)
			.ToolTipText(LOCTEXT("ChatSettingsTooltip", "Open the main Setup tab."))
			.OnClicked(this, &SHyperAIStudioQuickActionWindow::OnOpenWorkbenchClicked)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.VAlign(VAlign_Center)
				[
					SNew(SImage).Image(FAppStyle::GetBrush(TEXT("Icons.Settings")))
				]
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.VAlign(VAlign_Center)
				.Padding(5.0f, 0.0f, 0.0f, 0.0f)
				[
					SNew(STextBlock)
					.Text_Lambda([this]()
					{
						return Status.IsReady() ? FText::GetEmpty() : LOCTEXT("ChatOpenSetup", "Open Setup");
					})
				]
			]
		];
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildAgentSelector()
{
	return SAssignNew(AgentComboBox, SComboBox<TSharedPtr<FString>>)
		.OptionsSource(&AgentOptions)
		.InitiallySelectedItem(SelectedAgent)
		.IsEnabled_Lambda([this]() { return Status.IsReady() && HasUsableSelectedAgent(); })
		.OnGenerateWidget_Lambda([](TSharedPtr<FString> Item)
		{
			return SNew(STextBlock).Text(FText::FromString(Item.IsValid() ? *Item : FString()));
		})
			.OnSelectionChanged_Lambda([this](TSharedPtr<FString> Item, ESelectInfo::Type SelectInfo)
			{
				if (Item.IsValid())
				{
					SelectedAgent = Item;
					if (SelectInfo == ESelectInfo::Direct)
					{
						return;
					}

					LastMessage = FText::Format(
						LOCTEXT("TerminalAgentSwitching", "Switching embedded terminal to {0}."),
						FText::FromString(*Item));
					ResetTranscript();
					QueueTerminalStartup(true, true);
				}
			})
		[
			SNew(STextBlock)
			.Text_Lambda([this]()
			{
				return FText::FromString(FString::Printf(TEXT("Agent: %s"), SelectedAgent.IsValid() ? **SelectedAgent : TEXT("None")));
			})
		];
}

TSharedRef<SWidget> SHyperAIStudioQuickActionWindow::BuildButton(const FText& Label, const FText& ToolTip, FOnClicked OnClicked) const
{
	return SNew(SButton)
		.Text(Label)
		.ToolTipText(ToolTip)
		.OnClicked(OnClicked);
}

FReply SHyperAIStudioQuickActionWindow::OnRefreshClicked()
{
	LastMessage = HyperAIStudio::QuickAction::RefreshingMessage();
	AddTranscriptLine(TEXT("Refreshing readiness probe..."));
	RefreshStatus();
	return FReply::Handled();
}

FReply SHyperAIStudioQuickActionWindow::OnUseExamplePromptClicked(FString ExamplePrompt)
{
	FPlatformApplicationMisc::ClipboardCopy(*ExamplePrompt);
	LastMessage = LOCTEXT("ExampleLoaded", "Example message copied. Paste it into the embedded terminal when the agent prompt is visible.");
	AddTranscriptLine(TEXT("Example prompt copied for manual terminal paste."));
	return FReply::Handled();
}

FReply SHyperAIStudioQuickActionWindow::OnPreparePromptClicked(FString AgentName)
{
	if (!HasUsableSelectedAgent())
	{
		LastMessage = LOCTEXT("NoUsableAgentCopy", "No usable agent is selected. Open Agents to install or configure an agent first.");
		AddTranscriptLine(LastMessage.ToString());
		return FReply::Handled();
	}

	FText Message;
	const bool bOk = Service->CreateQuickConnectPromptPackage(AgentName, LastPromptPackage, Message);
	LastMessage = bOk ? Message : FText::Format(LOCTEXT("PromptCopyFailed", "Prompt copy failed: {0}"), Message);
	AddTranscriptLine(LastMessage.ToString());
	return FReply::Handled();
}

FReply SHyperAIStudioQuickActionWindow::OnOpenExternalAgentClicked(FString AgentName)
{
	if (!HasUsableSelectedAgent())
	{
		LastMessage = LOCTEXT("NoUsableAgentOpen", "No usable agent is selected. Open Agents to install or configure an agent first.");
		AddTranscriptLine(LastMessage.ToString());
		return FReply::Handled();
	}

	FText Message;
	const bool bOk = Service->CreateQuickConnectPromptPackage(AgentName, LastPromptPackage, Message)
		&& Service->OpenTerminalForPrompt(LastPromptPackage, Message);
	LastMessage = bOk
		? Message
		: FText::Format(LOCTEXT("ExternalAgentOpenFailed", "Open agent failed: {0}"), Message);
	AddTranscriptLine(LastMessage.ToString());
	return FReply::Handled();
}

FReply SHyperAIStudioQuickActionWindow::OnToggleTerminalAgentClicked()
{
	if (bTerminalStartupPaused)
	{
		const FString AgentName = GetSelectedAgentName();
		const FString AgentLabel = AgentName.IsEmpty() ? TEXT("the selected agent") : AgentName;
		LastMessage = FText::Format(
			LOCTEXT("TerminalAgentStarting", "Starting {0} in a fresh embedded terminal."),
			FText::FromString(AgentLabel));
		ResetTranscript();
		QueueTerminalStartup(true, true);
		return FReply::Handled();
	}

	const FString StoppedAgentName = ActiveTerminalAgentName.IsEmpty() ? GetSelectedAgentName() : ActiveTerminalAgentName;
	bTerminalStartupPaused = true;
	bTerminalStartupSent = false;
	ActiveTerminalAgentName.Reset();
	RecreateTerminalSession();
	const FString StoppedAgentLabel = StoppedAgentName.IsEmpty() ? TEXT("the embedded agent") : StoppedAgentName;
	LastMessage = FText::Format(
		LOCTEXT("TerminalAgentStopped", "Stopped {0}. Use Start Agent or choose another agent to launch a fresh terminal session."),
		FText::FromString(StoppedAgentLabel));
	ResetTranscript();
	return FReply::Handled();
}

FReply SHyperAIStudioQuickActionWindow::OnOpenWorkbenchClicked()
{
	if (OnOpenWorkbench.IsBound())
	{
		OnOpenWorkbench.Execute();
	}
	return FReply::Handled();
}

void SHyperAIStudioQuickActionWindow::RefreshStatus()
{
	if (!Service.IsValid())
	{
		return;
	}

	bRefreshing = true;
	Status = Service->GetStatusSync();
	TWeakPtr<SHyperAIStudioQuickActionWindow> WeakThis = StaticCastSharedRef<SHyperAIStudioQuickActionWindow>(AsShared());
	Service->RefreshStatusAsync([WeakThis](const FHyperAIStudioStatus& NewStatus)
	{
		if (const TSharedPtr<SHyperAIStudioQuickActionWindow> Pinned = WeakThis.Pin())
		{
			const bool bShouldUpdateDefaultMessage = HyperAIStudio::QuickAction::IsDefaultStatusMessage(Pinned->LastMessage);
			Pinned->Status = NewStatus;
			Pinned->bRefreshing = NewStatus.bProbeInProgress;
			if (bShouldUpdateDefaultMessage)
			{
				Pinned->LastMessage = HyperAIStudio::QuickAction::MessageForStatus(NewStatus);
			}
			Pinned->RefreshAgentOptions();
			Pinned->ResetTranscript();
			Pinned->QueueTerminalStartup(false);
		}
	});
}

void SHyperAIStudioQuickActionWindow::RefreshAgentOptions()
{
	if (!Service.IsValid())
	{
		return;
	}

	const FString PreviousAgent = GetSelectedAgentName();
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	const FString PreferredAgent = Settings ? Settings->PreferredAgent : FString();
	const FString ProjectRoot = FHyperAIStudioService::GetProjectRoot();
	CachedPrerequisites = Service->GetPrerequisites();

	AgentOptions.Reset();
	auto AddAgent = [this](const FString& AgentName)
	{
		if (!AgentOptions.ContainsByPredicate([&AgentName](const TSharedPtr<FString>& Existing)
		{
			return Existing.IsValid() && Existing->Equals(AgentName, ESearchCase::IgnoreCase);
		}))
		{
			AgentOptions.Add(MakeShared<FString>(AgentName));
		}
	};

	for (const HyperAIStudio::QuickAction::FAgentRoute& Route : HyperAIStudio::QuickAction::BuiltInAgentRoutes())
	{
		const bool bConfigured = FPaths::FileExists(FPaths::Combine(ProjectRoot, Route.ConfigPath));
		const bool bInstalled = HyperAIStudio::QuickAction::IsPrerequisiteAvailable(CachedPrerequisites, Route.PrerequisiteId);
		const bool bEnabled = !Settings || Settings->IsBuiltInAgentEnabled(Route.Name);
		if (bEnabled && bConfigured && bInstalled)
		{
			AddAgent(Route.Name);
		}
	}

	if (Settings)
	{
		for (const FHyperAIStudioCustomAgentEntry& CustomAgent : Settings->CustomAgents)
		{
			const FString Name = CustomAgent.Name.TrimStartAndEnd();
			const FString LaunchCommand = CustomAgent.LaunchCommand.TrimStartAndEnd();
			if (CustomAgent.bEnabled && !Name.IsEmpty() && !LaunchCommand.IsEmpty())
			{
				AddAgent(Name);
			}
		}
	}

	if (AgentOptions.Num() == 0)
	{
		AgentOptions.Add(MakeShared<FString>(HyperAIStudio::QuickAction::NoUsableAgentsLabel()));
	}

	const FString DesiredAgent = !PreviousAgent.IsEmpty() ? PreviousAgent : PreferredAgent;
	SelectedAgent = AgentOptions[0];
	for (const TSharedPtr<FString>& Agent : AgentOptions)
	{
		if (Agent.IsValid() && Agent->Equals(DesiredAgent, ESearchCase::IgnoreCase))
		{
			SelectedAgent = Agent;
			break;
		}
	}

	if (AgentComboBox.IsValid())
	{
		AgentComboBox->RefreshOptions();
		AgentComboBox->SetSelectedItem(SelectedAgent);
	}
}

void SHyperAIStudioQuickActionWindow::ResetTranscript()
{
	TranscriptLines.Reset();
	AddTranscriptLine(TEXT("HyperAIStudio Chat"));
	AddTranscriptLine(FString::Printf(TEXT("Status: %s"), *GetReadinessText().ToString()));
	AddTranscriptLine(FString::Printf(TEXT("Endpoint: %s"), Status.Endpoint.IsEmpty() ? TEXT("<not configured>") : *Status.Endpoint));

	if (Status.bProbeInProgress || bRefreshing)
	{
		AddTranscriptLine(TEXT("Unreal MCP: checking initialize and tools/list..."));
	}
	else if (Status.bToolsListReachable)
	{
		if (Status.ProbeToolCount > 0 && Status.ProbeToolCount <= 3)
		{
			AddTranscriptLine(TEXT("Unreal MCP: reachable; tools/list returned tool-search meta-tools. HyperAIStudio will not expand them automatically."));
		}
		else if (Status.ProbeToolCount > 0)
		{
			AddTranscriptLine(FString::Printf(TEXT("Unreal MCP: reachable, tools/list returned %d tools."), Status.ProbeToolCount));
		}
		else
		{
			AddTranscriptLine(TEXT("Unreal MCP: reachable."));
		}
	}
	else if (Status.bPortListening)
	{
		AddTranscriptLine(TEXT("Unreal MCP: port is listening, but tools/list is not reachable yet."));
	}
	else
	{
		AddTranscriptLine(TEXT("Unreal MCP: not reachable yet."));
	}

	if (!Status.ProbeMessage.IsEmpty())
	{
		AddTranscriptLine(FString::Printf(TEXT("Probe: %s"), *Status.ProbeMessage));
	}

	AddTranscriptLine(GetSelectedAgentStatusLine());
	AddTranscriptLine(TEXT("Context: Manual unless opened from a Content Browser, level selection, or Blueprint context action."));
	AddTranscriptLine(FString::Printf(TEXT("Last action: %s"), *LastMessage.ToString()));
}

void SHyperAIStudioQuickActionWindow::AddTranscriptLine(const FString& Line)
{
	if (Line.IsEmpty())
	{
		return;
	}

	TranscriptLines.Add(Line);
	constexpr int32 MaxTranscriptLines = 80;
	if (TranscriptLines.Num() > MaxTranscriptLines)
	{
		TranscriptLines.RemoveAt(0, TranscriptLines.Num() - MaxTranscriptLines);
	}

	Invalidate(EInvalidateWidgetReason::Paint);
}

EActiveTimerReturnType SHyperAIStudioQuickActionWindow::RunDeferredRefresh(double CurrentTime, float DeltaTime)
{
	RefreshStatus();
	return EActiveTimerReturnType::Stop;
}

EActiveTimerReturnType SHyperAIStudioQuickActionWindow::RunDeferredTerminalStartup(double CurrentTime, float DeltaTime)
{
	if (bTerminalStartupPaused)
	{
		return EActiveTimerReturnType::Stop;
	}

	if (bTerminalStartupSent)
	{
		return EActiveTimerReturnType::Stop;
	}

	if (!TerminalWidget.IsValid() || !TerminalWidget->IsSessionRunning())
	{
		return EActiveTimerReturnType::Continue;
	}

	if (!Status.IsReady())
	{
		return EActiveTimerReturnType::Stop;
	}

	const FString AgentName = GetSelectedAgentName();
	TerminalWidget->ExecuteCommand(BuildTerminalBootstrapCommand(AgentName));
	bTerminalStartupSent = true;
	ActiveTerminalAgentName = AgentName;
	Invalidate(EInvalidateWidgetReason::Paint);
	return EActiveTimerReturnType::Stop;
}

EActiveTimerReturnType SHyperAIStudioQuickActionWindow::RunDeferredVisibleTerminalCommand(double CurrentTime, float DeltaTime)
{
	if (!bVisibleTerminalCommandPending)
	{
		return EActiveTimerReturnType::Stop;
	}

	if (!TerminalWidget.IsValid() || !TerminalWidget->IsSessionRunning())
	{
		return EActiveTimerReturnType::Continue;
	}

	TerminalWidget->ExecuteCommand(PendingVisibleTerminalCommand);
	AddTranscriptLine(FString::Printf(TEXT("Visible terminal command started: %s"), *PendingVisibleTerminalLabel));
	PendingVisibleTerminalCommand.Empty();
	PendingVisibleTerminalLabel.Empty();
	bVisibleTerminalCommandPending = false;
	Invalidate(EInvalidateWidgetReason::Paint);
	return EActiveTimerReturnType::Stop;
}

EActiveTimerReturnType SHyperAIStudioQuickActionWindow::RunQueuedVisibleTerminalCommandPoll(double CurrentTime, float DeltaTime)
{
	if (!bVisibleTerminalCommandPending)
	{
		TArray<HyperAIStudio::QuickAction::FVisibleTerminalCommand>& Queue = HyperAIStudio::QuickAction::QueuedVisibleTerminalCommands();
		if (Queue.Num() > 0)
		{
			const HyperAIStudio::QuickAction::FVisibleTerminalCommand Command = Queue[0];
			Queue.RemoveAt(0);
			RunVisibleTerminalCommand(Command.Command, Command.Label);
		}
	}

	return EActiveTimerReturnType::Continue;
}

void SHyperAIStudioQuickActionWindow::QueueTerminalStartup(bool bForce, bool bResetTerminal)
{
	const FString AgentName = GetSelectedAgentName();
	if (!bForce && bTerminalStartupPaused)
	{
		return;
	}

	if (!bForce && bTerminalStartupSent && ActiveTerminalAgentName.Equals(AgentName, ESearchCase::IgnoreCase))
	{
		return;
	}

	if (bResetTerminal)
	{
		RecreateTerminalSession();
	}

	bTerminalStartupPaused = false;
	bTerminalStartupSent = false;
	ActiveTerminalAgentName.Reset();
	RegisterActiveTimer(0.15f, FWidgetActiveTimerDelegate::CreateSP(this, &SHyperAIStudioQuickActionWindow::RunDeferredTerminalStartup));
}

void SHyperAIStudioQuickActionWindow::RecreateTerminalSession()
{
	if (TerminalHost.IsValid())
	{
		TerminalHost->SetContent(BuildTerminalSessionWidget());
	}
	else
	{
		TerminalWidget.Reset();
	}

	if (TerminalScrollBar.IsValid())
	{
		TerminalScrollBar->SetState(0.0f, 1.0f);
	}

	Invalidate(EInvalidateWidgetReason::LayoutAndVolatility);
}

FString SHyperAIStudioQuickActionWindow::GetTerminalLaunchCommandForAgent(const FString& AgentName) const
{
	if (const HyperAIStudio::QuickAction::FAgentRoute* Route = HyperAIStudio::QuickAction::FindBuiltInRoute(AgentName))
	{
		return FHyperAIStudioService::GetAgentTerminalLaunchCommand(Route->Name);
	}

	if (const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>())
	{
		const FHyperAIStudioCustomAgentEntry* CustomAgent = Settings->CustomAgents.FindByPredicate([&AgentName](const FHyperAIStudioCustomAgentEntry& Entry)
		{
			return Entry.Name.Equals(AgentName, ESearchCase::IgnoreCase);
		});
		if (CustomAgent)
		{
			return CustomAgent->LaunchCommand.TrimStartAndEnd();
		}
	}

	return FString();
}

FString SHyperAIStudioQuickActionWindow::BuildTerminalBootstrapCommand(const FString& AgentName) const
{
	const FString ProjectRoot = FHyperAIStudioService::GetProjectRoot();
	const FString LaunchCommand = GetTerminalLaunchCommandForAgent(AgentName);
	return BuildTerminalBootstrapCommandForStatus(Status, AgentName, ProjectRoot, LaunchCommand);
}

FString SHyperAIStudioQuickActionWindow::BuildTerminalBootstrapCommandForStatus(const FHyperAIStudioStatus& InStatus, const FString& AgentName, const FString& ProjectRoot, const FString& LaunchCommand)
{
	const FString Endpoint = InStatus.Endpoint.IsEmpty() ? TEXT("<not configured>") : InStatus.Endpoint;
	const FString ResolvedProjectRoot = ProjectRoot.IsEmpty() ? FHyperAIStudioService::GetProjectRoot() : ProjectRoot;
	TArray<FString> Commands;
	Commands.Add(TEXT("set TERM=xterm-256color"));
	Commands.Add(FString::Printf(TEXT("cd /d \"%s\""), *ResolvedProjectRoot));
	Commands.Add(TEXT("echo HyperAIStudio Terminal"));
	Commands.Add(FString::Printf(TEXT("echo Status: %s"), *HyperAIStudio::QuickAction::EscapeForCmdEcho(GetReadinessTextForStatus(InStatus, InStatus.bProbeInProgress).ToString())));
	Commands.Add(FString::Printf(TEXT("echo Endpoint: %s"), *HyperAIStudio::QuickAction::EscapeForCmdEcho(Endpoint)));
	if (AgentName.IsEmpty() || LaunchCommand.IsEmpty())
	{
		Commands.Add(TEXT("echo Agent: none usable. Open Setup or Agents, install a CLI agent, then reopen HyperAI Chat."));
	}
	else if (!InStatus.IsReady())
	{
		Commands.Add(FString::Printf(TEXT("echo Agent: %s"), *HyperAIStudio::QuickAction::EscapeForCmdEcho(AgentName)));
		Commands.Add(TEXT("echo Setup is not ready yet. Complete setup before starting the agent CLI."));
	}
	else
	{
		Commands.Add(FString::Printf(TEXT("echo Agent: %s"), *HyperAIStudio::QuickAction::EscapeForCmdEcho(AgentName)));
		Commands.Add(TEXT("echo Starting agent CLI from the Unreal project root..."));
		Commands.Add(FString::Printf(TEXT("( %s ) & echo Agent CLI exited. If no agent prompt is visible, fix the CLI error above or use Copy Prompt."), *LaunchCommand));
	}

	return FString::Printf(TEXT("cmd /d /s /k \"%s\""), *FString::Join(Commands, TEXT(" && ")));
}

FString SHyperAIStudioQuickActionWindow::GetSelectedAgentName() const
{
	return SelectedAgent.IsValid() && *SelectedAgent != HyperAIStudio::QuickAction::NoUsableAgentsLabel()
		? *SelectedAgent
		: FString();
}

bool SHyperAIStudioQuickActionWindow::HasUsableSelectedAgent() const
{
	return !GetSelectedAgentName().IsEmpty();
}

FString SHyperAIStudioQuickActionWindow::GetSelectedAgentStatusLine() const
{
	const FString AgentName = GetSelectedAgentName();
	if (AgentName.IsEmpty())
	{
		return TEXT("Agent: none usable. Open Agents to install or configure Codex, VS Code, Claude Code, Gemini, Cursor, or a custom route.");
	}

	const HyperAIStudio::QuickAction::FAgentRoute* Route = HyperAIStudio::QuickAction::FindBuiltInRoute(AgentName);
	if (!Route)
	{
		return FString::Printf(TEXT("Agent: %s (custom/manual route)."), *AgentName);
	}

	const FString ProjectRoot = FHyperAIStudioService::GetProjectRoot();
	const bool bConfigured = FPaths::FileExists(FPaths::Combine(ProjectRoot, Route->ConfigPath));
	const bool bInstalled = HyperAIStudio::QuickAction::IsPrerequisiteAvailable(CachedPrerequisites, Route->PrerequisiteId);
	return FString::Printf(TEXT("Agent: %s, app %s, config %s (%s)."),
		*AgentName,
		bInstalled ? TEXT("installed") : TEXT("missing"),
		bConfigured ? TEXT("configured") : TEXT("missing"),
		*Route->ConfigPath);
}

FText SHyperAIStudioQuickActionWindow::GetTranscriptText() const
{
	return FText::FromString(FString::Join(TranscriptLines, LINE_TERMINATOR));
}

FText SHyperAIStudioQuickActionWindow::GetReadinessText() const
{
	return GetReadinessTextForStatus(Status, bRefreshing);
}

FText SHyperAIStudioQuickActionWindow::GetReadinessTextForStatus(const FHyperAIStudioStatus& InStatus, bool bIsRefreshing)
{
	if (InStatus.IsReady())
	{
		return LOCTEXT("ReadyBadge", "Ready");
	}
	if (bIsRefreshing || InStatus.bProbeInProgress)
	{
		return LOCTEXT("CheckingBadge", "Checking");
	}
	return LOCTEXT("SetupBadge", "Setup needed");
}

FSlateColor SHyperAIStudioQuickActionWindow::GetReadinessColor() const
{
	if (Status.IsReady())
	{
		return HyperAIStudio::QuickAction::GoodColor();
	}
	if (bRefreshing || Status.bProbeInProgress)
	{
		return HyperAIStudio::QuickAction::WarningColor();
	}
	return HyperAIStudio::QuickAction::ErrorColor();
}

FText SHyperAIStudioQuickActionWindow::GetNextActionText() const
{
	return GetNextActionTextForStatus(Status, bRefreshing);
}

FText SHyperAIStudioQuickActionWindow::GetNextActionTextForStatus(const FHyperAIStudioStatus& InStatus, bool bIsRefreshing)
{
	if (InStatus.IsReady())
	{
		return LOCTEXT("ReadyNextAction", "Next useful action: type directly in the embedded agent terminal. Copy Prompt is only for manual handoff fallback.");
	}
	if (bIsRefreshing || InStatus.bProbeInProgress)
	{
		return LOCTEXT("CheckingNextAction", "Next useful action: wait for the MCP readiness probe to finish, then choose a handoff action.");
	}
	if (!InStatus.bUnrealMCPModuleAvailable)
	{
		return LOCTEXT("ModuleNextAction", "Next useful action: enable the required Unreal MCP plugins from the full HyperAIStudio workbench.");
	}
	if (!InStatus.bAgentFilesReady || !InStatus.bUnrealMCPSettingsConfigured)
	{
		return LOCTEXT("SetupNextAction", "Next useful action: start setup to configure Unreal MCP and generate agent files.");
	}
	if (InStatus.ConfiguredAgentCount <= 0)
	{
		return LOCTEXT("AgentConfigNextAction", "Next useful action: enable one installed agent with generated config before using Chat / Terminal.");
	}
	return LOCTEXT("ServerNextAction", "Next useful action: start or refresh Unreal MCP from the full workbench.");
}

#undef LOCTEXT_NAMESPACE
