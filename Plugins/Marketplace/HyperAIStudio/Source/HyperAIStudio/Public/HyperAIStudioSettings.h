// Games by Hyper 2026.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "HyperAIStudioSettings.generated.h"

UENUM()
enum class EHyperAIStudioMCPTransport : uint8
{
	StreamableHttp UMETA(DisplayName = "Streamable HTTP"),
	Command UMETA(DisplayName = "Command")
};

USTRUCT()
struct FHyperAIStudioMCPServerEntry
{
	GENERATED_BODY()

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	FString Id = TEXT("custom-mcp");

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	FString DisplayName = TEXT("Custom MCP Server");

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	FString Description;

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	EHyperAIStudioMCPTransport Transport = EHyperAIStudioMCPTransport::StreamableHttp;

	UPROPERTY(Config, EditAnywhere, Category = "MCP", meta = (EditCondition = "Transport == EHyperAIStudioMCPTransport::StreamableHttp"))
	FString Url = TEXT("http://127.0.0.1:9000/mcp");

	UPROPERTY(Config, EditAnywhere, Category = "MCP", meta = (EditCondition = "Transport == EHyperAIStudioMCPTransport::Command"))
	FString Command;

	UPROPERTY(Config, EditAnywhere, Category = "MCP", meta = (EditCondition = "Transport == EHyperAIStudioMCPTransport::Command"))
	TArray<FString> Arguments;

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	int32 Priority = 100;

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	TArray<FString> Domains;

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	TArray<FString> TargetClients;

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	TArray<FString> AgentInstructions;

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	FString SetupNotes;

	UPROPERTY(Config, EditAnywhere, Category = "MCP")
	bool bEnabled = false;
};

USTRUCT()
struct FHyperAIStudioCustomAgentEntry
{
	GENERATED_BODY()

	UPROPERTY(Config, EditAnywhere, Category = "Agent")
	FString Name = TEXT("Custom Agent");

	UPROPERTY(Config, EditAnywhere, Category = "Agent")
	FString LaunchCommand;

	UPROPERTY(Config, EditAnywhere, Category = "Agent")
	FString WorkingDirectory;

	UPROPERTY(Config, EditAnywhere, Category = "Agent")
	FString IntegrationMode = TEXT("Prompt only");

	UPROPERTY(Config, EditAnywhere, Category = "Agent")
	FString PromptTemplate;

	UPROPERTY(Config, EditAnywhere, Category = "Agent")
	bool bEnabled = true;
};

UCLASS(Config = EditorPerProjectUserSettings, DefaultConfig, meta = (DisplayName = "HyperAIStudio"))
class HYPERAISTUDIO_API UHyperAIStudioSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UPROPERTY(Config, EditAnywhere, Category = "First Run")
	bool bShowWelcomeOnStartup = true;

	UPROPERTY(Config, EditAnywhere, Category = "Unreal MCP", meta = (ClampMin = "1", ClampMax = "65535"))
	uint32 UnrealMCPPort = 8000;

	UPROPERTY(Config, EditAnywhere, Category = "Unreal MCP")
	FString UnrealMCPUrlPath = TEXT("/mcp");

	UPROPERTY(Config, EditAnywhere, Category = "Unreal MCP")
	bool bAutoStartUnrealMCP = true;

	UPROPERTY(Config, EditAnywhere, Category = "Unreal MCP")
	bool bEnableToolSearch = true;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Files")
	bool bGenerateCodexConfig = true;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Files")
	bool bGenerateClaudeConfig = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Files")
	bool bGenerateCursorConfig = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Files")
	bool bGenerateVSCodeConfig = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Files")
	bool bGenerateGeminiConfig = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Files")
	bool bGenerateClaudeMarkdown = false;

	UPROPERTY(Config, EditAnywhere, Category = "Community MCP")
	TArray<FHyperAIStudioMCPServerEntry> ExtraServers;

	UPROPERTY(Config, EditAnywhere, Category = "Custom Agents")
	TArray<FHyperAIStudioCustomAgentEntry> CustomAgents;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	FString PreferredAgent = TEXT("Codex");

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bEnableCodexAgent = true;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bEnableClaudeAgent = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bEnableGeminiAgent = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bEnableCursorAgent = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bEnableVSCodeAgent = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bAllowClipboardPromptCopy = true;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bAllowTerminalLaunch = true;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bAllowExternalAgentLaunch = false;

	UPROPERTY(Config, EditAnywhere, Category = "Agent Workflow")
	bool bRequireConfirmationForDestructiveActions = true;

	UPROPERTY(Config, EditAnywhere, Category = "Documentation")
	FString DocumentationUrl = TEXT("https://gamesbyhyper.com/docs/project-foundations/hyper-ai-studio/");

	bool IsBuiltInAgentEnabled(const FString& AgentName) const
	{
		if (AgentName.Contains(TEXT("Codex"), ESearchCase::IgnoreCase))
		{
			return bEnableCodexAgent;
		}
		if (AgentName.Contains(TEXT("Claude"), ESearchCase::IgnoreCase))
		{
			return bEnableClaudeAgent;
		}
		if (AgentName.Contains(TEXT("Gemini"), ESearchCase::IgnoreCase))
		{
			return bEnableGeminiAgent;
		}
		if (AgentName.Contains(TEXT("Cursor"), ESearchCase::IgnoreCase))
		{
			return bEnableCursorAgent;
		}
		if (AgentName.Contains(TEXT("VS Code"), ESearchCase::IgnoreCase)
			|| AgentName.Contains(TEXT("VSCode"), ESearchCase::IgnoreCase)
			|| AgentName.Contains(TEXT("Copilot"), ESearchCase::IgnoreCase))
		{
			return bEnableVSCodeAgent;
		}
		return true;
	}

	void SetBuiltInAgentEnabled(const FString& AgentName, bool bEnabled)
	{
		if (AgentName.Contains(TEXT("Codex"), ESearchCase::IgnoreCase))
		{
			bEnableCodexAgent = bEnabled;
			if (bEnabled)
			{
				bGenerateCodexConfig = true;
			}
			return;
		}
			if (AgentName.Contains(TEXT("Claude"), ESearchCase::IgnoreCase))
			{
				bEnableClaudeAgent = bEnabled;
				if (bEnabled)
				{
					bGenerateClaudeConfig = true;
					bGenerateClaudeMarkdown = true;
				}
				return;
			}
		if (AgentName.Contains(TEXT("Gemini"), ESearchCase::IgnoreCase))
		{
			bEnableGeminiAgent = bEnabled;
			if (bEnabled)
			{
				bGenerateGeminiConfig = true;
			}
			return;
		}
		if (AgentName.Contains(TEXT("Cursor"), ESearchCase::IgnoreCase))
		{
			bEnableCursorAgent = bEnabled;
			if (bEnabled)
			{
				bGenerateCursorConfig = true;
			}
			return;
		}
		if (AgentName.Contains(TEXT("VS Code"), ESearchCase::IgnoreCase)
			|| AgentName.Contains(TEXT("VSCode"), ESearchCase::IgnoreCase)
			|| AgentName.Contains(TEXT("Copilot"), ESearchCase::IgnoreCase))
		{
			bEnableVSCodeAgent = bEnabled;
			if (bEnabled)
			{
				bGenerateVSCodeConfig = true;
			}
		}
	}

	bool EnsureEnabledBuiltInAgentConfigsSelected()
	{
		bool bChanged = false;
		if (bEnableCodexAgent && !bGenerateCodexConfig)
		{
			bGenerateCodexConfig = true;
			bChanged = true;
		}
			if (bEnableClaudeAgent && !bGenerateClaudeConfig)
			{
				bGenerateClaudeConfig = true;
				bChanged = true;
			}
			if (bEnableClaudeAgent && !bGenerateClaudeMarkdown)
			{
				bGenerateClaudeMarkdown = true;
				bChanged = true;
			}
		if (bEnableGeminiAgent && !bGenerateGeminiConfig)
		{
			bGenerateGeminiConfig = true;
			bChanged = true;
		}
		if (bEnableCursorAgent && !bGenerateCursorConfig)
		{
			bGenerateCursorConfig = true;
			bChanged = true;
		}
		if (bEnableVSCodeAgent && !bGenerateVSCodeConfig)
		{
			bGenerateVSCodeConfig = true;
			bChanged = true;
		}
		return bChanged;
	}
};
