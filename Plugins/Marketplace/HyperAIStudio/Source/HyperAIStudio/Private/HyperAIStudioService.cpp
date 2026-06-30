// Games by Hyper 2026.

#include "HyperAIStudioService.h"

#include "AssetRegistry/AssetData.h"
#include "ContentBrowserModule.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphNode.h"
#include "EdGraph/EdGraphPin.h"
#include "EdGraphNode_Comment.h"
#include "Editor.h"
#include "Engine/Blueprint.h"
#include "Engine/Selection.h"
#include "Engine/World.h"
#include "Framework/Docking/TabManager.h"
#include "GameFramework/Actor.h"
#include "GraphEditor.h"
#include "HAL/PlatformApplicationMisc.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformMisc.h"
#include "HttpModule.h"
#include "IModelContextProtocolModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Interfaces/IPluginManager.h"
#include "Interfaces/IProjectManager.h"
#include "IContentBrowserSingleton.h"
#include "JsonObjectConverter.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ModelContextProtocol.h"
#include "ModelContextProtocolServer.h"
#include "ModelContextProtocolSettings.h"
#include "Modules/ModuleManager.h"
#include "ScopedTransaction.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "HAL/PlatformProcess.h"
#include "SocketSubsystem.h"
#include "Sockets.h"
#include "Widgets/Docking/SDockTab.h"

namespace HyperAIStudio::Private
{
	static const TCHAR* ManagedMarkdownBegin = TEXT("<!-- BEGIN HYPERAISTUDIO MANAGED BLOCK -->");
	static const TCHAR* ManagedMarkdownEnd = TEXT("<!-- END HYPERAISTUDIO MANAGED BLOCK -->");
	static const TCHAR* ManagedTomlBegin = TEXT("# BEGIN HYPERAISTUDIO MANAGED MCP");
	static const TCHAR* ManagedTomlEnd = TEXT("# END HYPERAISTUDIO MANAGED MCP");

	FString CleanUrlPath(FString UrlPath)
	{
		UModelContextProtocolSettings::EnforceValidServerUrlPath(UrlPath);
		return UrlPath;
	}

	FString EscapeJsonString(const FString& Value)
	{
		FString Out = Value;
		Out.ReplaceInline(TEXT("\\"), TEXT("\\\\"));
		Out.ReplaceInline(TEXT("\""), TEXT("\\\""));
		Out.ReplaceInline(TEXT("\r"), TEXT("\\r"));
		Out.ReplaceInline(TEXT("\n"), TEXT("\\n"));
		return Out;
	}

	FString GetPluginBaseDir()
	{
		const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(TEXT("HyperAIStudio"));
		if (!Plugin.IsValid())
		{
			return FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectPluginsDir(), TEXT("HyperAIStudio")));
		}
		return FPaths::ConvertRelativePathToFull(Plugin->GetBaseDir());
	}

	FString GetPackagedMCPServerPath(const FString& ServerFolder, const FString& FileName)
	{
		return FPaths::ConvertRelativePathToFull(FPaths::Combine(GetPluginBaseDir(), TEXT("Resources"), TEXT("MCPServers"), ServerFolder, FileName));
	}

	void AddExecutableSearchDirectory(TArray<FString>& Directories, FString Directory)
	{
		Directory.TrimStartAndEndInline();
		Directory = Directory.TrimQuotes();
		if (Directory.IsEmpty())
		{
			return;
		}

		Directories.AddUnique(FPaths::ConvertRelativePathToFull(Directory));
	}

	FString GetEnvDirectory(const TCHAR* VariableName)
	{
		FString Value = FPlatformMisc::GetEnvironmentVariable(VariableName);
		Value.TrimStartAndEndInline();
		return Value.TrimQuotes();
	}

	void AddExecutableSearchDirectoriesMatching(TArray<FString>& Directories, const FString& RootDirectory, const FString& Wildcard, const FString& RelativeSuffix = FString())
	{
		if (RootDirectory.IsEmpty() || Wildcard.IsEmpty())
		{
			return;
		}

		TArray<FString> Matches;
		IFileManager::Get().FindFiles(Matches, *FPaths::Combine(RootDirectory, Wildcard), false, true);
		for (const FString& Match : Matches)
		{
			AddExecutableSearchDirectory(Directories, RelativeSuffix.IsEmpty()
				? FPaths::Combine(RootDirectory, Match)
				: FPaths::Combine(RootDirectory, Match, RelativeSuffix));
		}
	}

	void AppendKnownWindowsExecutableDirectories(TArray<FString>& Directories)
	{
#if PLATFORM_WINDOWS
		const FString UserProfile = GetEnvDirectory(TEXT("USERPROFILE"));
		const FString AppData = GetEnvDirectory(TEXT("APPDATA"));
		const FString LocalAppData = GetEnvDirectory(TEXT("LOCALAPPDATA"));
		const FString ProgramData = GetEnvDirectory(TEXT("ProgramData"));
		const FString ProgramFiles = GetEnvDirectory(TEXT("ProgramFiles"));
		const FString ProgramFilesX86 = GetEnvDirectory(TEXT("ProgramFiles(x86)"));

		if (!AppData.IsEmpty())
		{
			AddExecutableSearchDirectory(Directories, FPaths::Combine(AppData, TEXT("npm")));
		}
		if (!LocalAppData.IsEmpty())
		{
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("npm")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Microsoft"), TEXT("WindowsApps")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("OpenAI"), TEXT("Codex"), TEXT("bin")));
			AddExecutableSearchDirectoriesMatching(Directories, FPaths::Combine(LocalAppData, TEXT("OpenAI"), TEXT("Codex"), TEXT("bin")), TEXT("*"));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Programs"), TEXT("Microsoft VS Code"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Programs"), TEXT("Cursor"), TEXT("resources"), TEXT("app"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Programs"), TEXT("cursor"), TEXT("resources"), TEXT("app"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Programs"), TEXT("Claude")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Programs"), TEXT("Claude"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Programs"), TEXT("Claude"), TEXT("resources"), TEXT("app"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Programs"), TEXT("nodejs")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("Volta"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(LocalAppData, TEXT("fnm")));
			AddExecutableSearchDirectoriesMatching(Directories, FPaths::Combine(LocalAppData, TEXT("fnm_multishells")), TEXT("*"));
		}
		if (!UserProfile.IsEmpty())
		{
			AddExecutableSearchDirectory(Directories, FPaths::Combine(UserProfile, TEXT(".local"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(UserProfile, TEXT(".claude"), TEXT("local")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(UserProfile, TEXT(".codex"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(UserProfile, TEXT(".volta"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(UserProfile, TEXT(".bun"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(UserProfile, TEXT(".proto"), TEXT("shims")));
		}
		if (!ProgramData.IsEmpty())
		{
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramData, TEXT("chocolatey"), TEXT("bin")));
		}
		if (!ProgramFiles.IsEmpty())
		{
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFiles, TEXT("Microsoft VS Code"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFiles, TEXT("Cursor"), TEXT("resources"), TEXT("app"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFiles, TEXT("nodejs")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFiles, TEXT("Git"), TEXT("cmd")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFiles, TEXT("Git"), TEXT("bin")));
			AddExecutableSearchDirectoriesMatching(Directories, FPaths::Combine(ProgramFiles, TEXT("WindowsApps")), TEXT("OpenAI.Codex_*"), FPaths::Combine(TEXT("app"), TEXT("resources")));
		}
		if (!ProgramFilesX86.IsEmpty())
		{
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFilesX86, TEXT("Microsoft VS Code"), TEXT("bin")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFilesX86, TEXT("nodejs")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFilesX86, TEXT("Git"), TEXT("cmd")));
			AddExecutableSearchDirectory(Directories, FPaths::Combine(ProgramFilesX86, TEXT("Git"), TEXT("bin")));
		}
#endif
	}

	FString EscapeTomlString(const FString& Value)
	{
		FString Out = Value;
		Out.ReplaceInline(TEXT("\\"), TEXT("\\\\"));
		Out.ReplaceInline(TEXT("\""), TEXT("\\\""));
		Out.ReplaceInline(TEXT("\r"), TEXT("\\r"));
		Out.ReplaceInline(TEXT("\n"), TEXT("\\n"));
		return Out;
	}

	FString NormalizeServerId(const FString& RawId, const FString& Fallback)
	{
		FString Result;
		const FString Source = RawId.IsEmpty() ? Fallback : RawId;
		for (TCHAR Ch : Source.ToLower())
		{
			if ((Ch >= TEXT('a') && Ch <= TEXT('z')) || (Ch >= TEXT('0') && Ch <= TEXT('9')) || Ch == TEXT('-') || Ch == TEXT('_'))
			{
				Result.AppendChar(Ch);
			}
			else if (Ch == TEXT(' ') || Ch == TEXT('.') || Ch == TEXT('/'))
			{
				Result.AppendChar(TEXT('-'));
			}
		}
		return Result.IsEmpty() ? TEXT("custom-mcp") : Result;
	}

	bool EnsureDirectoryForFile(const FString& FilePath)
	{
		const FString Directory = FPaths::GetPath(FilePath);
		return IFileManager::Get().MakeDirectory(*Directory, true);
	}

	FString SanitizeBackupReason(const FString& Reason)
	{
		FString Result;
		for (const TCHAR Ch : Reason.ToLower())
		{
			if ((Ch >= TEXT('a') && Ch <= TEXT('z')) || (Ch >= TEXT('0') && Ch <= TEXT('9')) || Ch == TEXT('-') || Ch == TEXT('_'))
			{
				Result.AppendChar(Ch);
			}
			else if (Ch == TEXT(' ') || Ch == TEXT('.') || Ch == TEXT('/'))
			{
				Result.AppendChar(TEXT('-'));
			}
		}
		return Result.IsEmpty() ? TEXT("config") : Result;
	}

	bool BackupExistingFile(const FString& FilePath, const FString& Reason, TArray<FString>* BackupMessages)
	{
		if (!FPaths::FileExists(FilePath))
		{
			return true;
		}

		const FString BackupDir = FPaths::Combine(FPaths::GetPath(FilePath), TEXT(".hyperai-backups"));
		if (!IFileManager::Get().MakeDirectory(*BackupDir, true))
		{
			return false;
		}

		const FString BackupPath = FPaths::Combine(
			BackupDir,
			FString::Printf(
				TEXT("%s.%s.%lld.bak"),
				*FPaths::GetCleanFilename(FilePath),
				*SanitizeBackupReason(Reason),
				FDateTime::UtcNow().GetTicks()));

		if (IFileManager::Get().Copy(*BackupPath, *FilePath, false, true) != COPY_OK)
		{
			return false;
		}

		if (BackupMessages)
		{
			BackupMessages->Add(FPaths::ConvertRelativePathToFull(BackupPath));
		}
		return true;
	}

	bool WriteFileIfChanged(const FString& FilePath, const FString& Content)
	{
		EnsureDirectoryForFile(FilePath);

		FString Existing;
		if (FFileHelper::LoadFileToString(Existing, *FilePath) && Existing == Content)
		{
			return true;
		}

		return FFileHelper::SaveStringToFile(Content, *FilePath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	bool UpsertManagedBlock(const FString& FilePath, const FString& BlockContent, const FString& BeginMarker, const FString& EndMarker)
	{
		EnsureDirectoryForFile(FilePath);

		FString Existing;
		FFileHelper::LoadFileToString(Existing, *FilePath);

		const FString ManagedBlock = BeginMarker + LINE_TERMINATOR + BlockContent + LINE_TERMINATOR + EndMarker;
		const int32 BeginIndex = Existing.Find(BeginMarker);
		const int32 EndIndex = Existing.Find(EndMarker);

		if (BeginIndex != INDEX_NONE && EndIndex != INDEX_NONE && EndIndex >= BeginIndex)
		{
			const int32 ReplaceEnd = EndIndex + EndMarker.Len();
			Existing = Existing.Left(BeginIndex) + ManagedBlock + Existing.Mid(ReplaceEnd);
		}
		else if (Existing.IsEmpty())
		{
			Existing = ManagedBlock + LINE_TERMINATOR;
		}
		else
		{
			Existing.TrimEndInline();
			Existing += LINE_TERMINATOR LINE_TERMINATOR;
			Existing += ManagedBlock;
			Existing += LINE_TERMINATOR;
		}

		return WriteFileIfChanged(FilePath, Existing);
	}

	bool SerializeJsonToFile(const FString& FilePath, const TSharedRef<FJsonObject>& RootObject)
	{
		FString Output;
		const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
		if (!FJsonSerializer::Serialize(RootObject, Writer))
		{
			return false;
		}
		Output += LINE_TERMINATOR;
		return WriteFileIfChanged(FilePath, Output);
	}

	bool LoadOrCreateJsonObject(const FString& FilePath, TSharedPtr<FJsonObject>& OutObject, TArray<FString>* BackupMessages)
	{
		FString Existing;
		if (!FFileHelper::LoadFileToString(Existing, *FilePath) || Existing.TrimStartAndEnd().IsEmpty())
		{
			OutObject = MakeShared<FJsonObject>();
			return true;
		}

		TSharedPtr<FJsonObject> Parsed;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Existing);
		if (FJsonSerializer::Deserialize(Reader, Parsed) && Parsed.IsValid())
		{
			OutObject = Parsed;
			return true;
		}

		if (!BackupExistingFile(FilePath, TEXT("invalid-json"), BackupMessages))
		{
			return false;
		}

		OutObject = MakeShared<FJsonObject>();
		return true;
	}

	FString SerializeJsonObjectToString(const TSharedRef<FJsonObject>& Object)
	{
		FString Output;
		const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
		FJsonSerializer::Serialize(Object, Writer);
		return Output;
	}

	bool JsonObjectsEqual(const TSharedPtr<FJsonObject>& ExistingObject, const TSharedRef<FJsonObject>& NewObject)
	{
		if (!ExistingObject.IsValid())
		{
			return false;
		}

		return SerializeJsonObjectToString(ExistingObject.ToSharedRef()) == SerializeJsonObjectToString(NewObject);
	}

	TArray<FString> ReadStringArrayField(const TSharedRef<FJsonObject>& Object, const FString& FieldName)
	{
		TArray<FString> Result;
		const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
		if (!Object->TryGetArrayField(FieldName, Values) || !Values)
		{
			return Result;
		}

		for (const TSharedPtr<FJsonValue>& Value : *Values)
		{
			FString StringValue;
			if (Value.IsValid() && Value->TryGetString(StringValue) && !StringValue.IsEmpty())
			{
				Result.Add(StringValue);
			}
		}
		return Result;
	}

	FString JoinReadable(const TArray<FString>& Values, const FString& EmptyText)
	{
		return Values.Num() == 0 ? EmptyText : FString::Join(Values, TEXT(", "));
	}

	bool UpsertMcpServerJson(
		const FString& FilePath,
		const TSharedRef<FJsonObject>& RootObject,
		const FString& ServerContainerField,
		const FString& ServerId,
		const TSharedRef<FJsonObject>& ServerObject,
		TArray<FString>* BackupMessages,
		bool& bBackedUpBeforeReplacement)
	{
		TSharedPtr<FJsonObject> ServersObject;
		const TSharedPtr<FJsonObject>* ExistingServers = nullptr;
		if (RootObject->TryGetObjectField(ServerContainerField, ExistingServers) && ExistingServers && ExistingServers->IsValid())
		{
			ServersObject = *ExistingServers;
		}
		else
		{
			if (RootObject->HasField(ServerContainerField) && !bBackedUpBeforeReplacement)
			{
				if (!BackupExistingFile(FilePath, FString::Printf(TEXT("%s-not-object"), *ServerContainerField), BackupMessages))
				{
					return false;
				}
				bBackedUpBeforeReplacement = true;
			}

			ServersObject = MakeShared<FJsonObject>();
			RootObject->SetObjectField(ServerContainerField, ServersObject);
		}

		if (ServersObject->HasField(ServerId) && !bBackedUpBeforeReplacement)
		{
			const TSharedPtr<FJsonObject>* ExistingServerObject = nullptr;
			const bool bSameObject = ServersObject->TryGetObjectField(ServerId, ExistingServerObject)
				&& ExistingServerObject
				&& JsonObjectsEqual(*ExistingServerObject, ServerObject);
			if (!bSameObject)
			{
				if (!BackupExistingFile(FilePath, FString::Printf(TEXT("%s-replaced"), *ServerId), BackupMessages))
				{
					return false;
				}
				bBackedUpBeforeReplacement = true;
			}
		}

		ServersObject->SetObjectField(ServerId, ServerObject);
		return true;
	}

	TSharedRef<FJsonObject> MakeHttpServerObject(const FString& Url, bool bGemini)
	{
		TSharedRef<FJsonObject> ServerObject = MakeShared<FJsonObject>();
		if (bGemini)
		{
			ServerObject->SetStringField(TEXT("httpUrl"), Url);
		}
		else
		{
			ServerObject->SetStringField(TEXT("type"), TEXT("http"));
			ServerObject->SetStringField(TEXT("url"), Url);
		}
		return ServerObject;
	}

	TSharedRef<FJsonObject> MakeCommandServerObject(const FHyperAIStudioMCPServerEntry& Entry)
	{
		TSharedRef<FJsonObject> ServerObject = MakeShared<FJsonObject>();
		ServerObject->SetStringField(TEXT("command"), Entry.Command);

		TArray<TSharedPtr<FJsonValue>> Args;
		for (const FString& Argument : Entry.Arguments)
		{
			Args.Add(MakeShared<FJsonValueString>(Argument));
		}
		ServerObject->SetArrayField(TEXT("args"), Args);
		return ServerObject;
	}

	FString BuildCodexTomlBlock(const FString& Endpoint, const UHyperAIStudioSettings* Settings)
	{
		FString TomlBlock;
		TomlBlock += TEXT("# Generated by HyperAIStudio. Edit through Tools > HyperAIStudio or Editor Preferences > HyperAIStudio.") LINE_TERMINATOR;
		TomlBlock += TEXT("[mcp_servers.\"unreal-mcp\"]") LINE_TERMINATOR;
		TomlBlock += FString::Printf(TEXT("url = \"%s\"%s"), *EscapeTomlString(Endpoint), LINE_TERMINATOR);
		TomlBlock += TEXT("startup_timeout_sec = 30") LINE_TERMINATOR;
		TomlBlock += TEXT("tool_timeout_sec = 300") LINE_TERMINATOR;

		if (!Settings)
		{
			return TomlBlock;
		}

		TArray<FHyperAIStudioMCPServerEntry> SortedServers = Settings->ExtraServers;
		SortedServers.Sort([](const FHyperAIStudioMCPServerEntry& A, const FHyperAIStudioMCPServerEntry& B)
		{
			return A.Priority < B.Priority;
		});

		for (const FHyperAIStudioMCPServerEntry& Entry : SortedServers)
		{
			if (!Entry.bEnabled)
			{
				continue;
			}

			const FString ServerId = NormalizeServerId(Entry.Id, Entry.DisplayName);
			TomlBlock += LINE_TERMINATOR;
			TomlBlock += FString::Printf(TEXT("[mcp_servers.\"%s\"]%s"), *EscapeTomlString(ServerId), LINE_TERMINATOR);
			if (Entry.Transport == EHyperAIStudioMCPTransport::StreamableHttp)
			{
				TomlBlock += FString::Printf(TEXT("url = \"%s\"%s"), *EscapeTomlString(Entry.Url), LINE_TERMINATOR);
			}
			else
			{
				TomlBlock += FString::Printf(TEXT("command = \"%s\"%s"), *EscapeTomlString(Entry.Command), LINE_TERMINATOR);
				if (Entry.Arguments.Num() > 0)
				{
					TomlBlock += TEXT("args = [");
					for (int32 Index = 0; Index < Entry.Arguments.Num(); ++Index)
					{
						if (Index > 0)
						{
							TomlBlock += TEXT(", ");
						}
						TomlBlock += FString::Printf(TEXT("\"%s\""), *EscapeTomlString(Entry.Arguments[Index]));
					}
					TomlBlock += TEXT("]") LINE_TERMINATOR;
				}
			}
		}

		return TomlBlock;
	}

	FString BuildManagedCodexTomlPatch(const FString& Endpoint, const UHyperAIStudioSettings* Settings)
	{
		return FString::Printf(
			TEXT("%s%s%s%s%s%s"),
			ManagedTomlBegin,
			LINE_TERMINATOR,
			*BuildCodexTomlBlock(Endpoint, Settings),
			LINE_TERMINATOR,
			ManagedTomlEnd,
			LINE_TERMINATOR);
	}

	bool WriteMcpJsonFile(const FString& FilePath, const FString& ContainerField, const FString& Endpoint, const UHyperAIStudioSettings* Settings, bool bGemini, TArray<FString>* BackupMessages)
	{
		TSharedPtr<FJsonObject> RootObjectPtr;
		if (!LoadOrCreateJsonObject(FilePath, RootObjectPtr, BackupMessages) || !RootObjectPtr.IsValid())
		{
			return false;
		}

		bool bBackedUpBeforeReplacement = false;
		const TSharedRef<FJsonObject> RootObject = RootObjectPtr.ToSharedRef();
		if (!UpsertMcpServerJson(FilePath, RootObject, ContainerField, TEXT("unreal-mcp"), MakeHttpServerObject(Endpoint, bGemini), BackupMessages, bBackedUpBeforeReplacement))
		{
			return false;
		}

		for (const FHyperAIStudioMCPServerEntry& Entry : Settings->ExtraServers)
		{
			if (!Entry.bEnabled)
			{
				continue;
			}

			const FString ServerId = NormalizeServerId(Entry.Id, Entry.DisplayName);
			if (Entry.Transport == EHyperAIStudioMCPTransport::StreamableHttp && !Entry.Url.IsEmpty())
			{
				if (!UpsertMcpServerJson(FilePath, RootObject, ContainerField, ServerId, MakeHttpServerObject(Entry.Url, bGemini), BackupMessages, bBackedUpBeforeReplacement))
				{
					return false;
				}
			}
			else if (Entry.Transport == EHyperAIStudioMCPTransport::Command && !Entry.Command.IsEmpty())
			{
				if (!UpsertMcpServerJson(FilePath, RootObject, ContainerField, ServerId, MakeCommandServerObject(Entry), BackupMessages, bBackedUpBeforeReplacement))
				{
					return false;
				}
			}
		}

		return SerializeJsonToFile(FilePath, RootObject);
	}

	FString ExtractJsonPayloadFromResponse(const FString& Content)
	{
		const FString Trimmed = Content.TrimStartAndEnd();
		if (Trimmed.StartsWith(TEXT("{")) || Trimmed.StartsWith(TEXT("[")))
		{
			return Trimmed;
		}

		TArray<FString> Lines;
		Trimmed.ParseIntoArrayLines(Lines);
		TArray<FString> DataLines;
		for (const FString& Line : Lines)
		{
			const FString CleanLine = Line.TrimStartAndEnd();
			if (CleanLine.StartsWith(TEXT("data:")))
			{
				const FString Data = CleanLine.RightChop(5).TrimStartAndEnd();
				if (!Data.IsEmpty() && Data != TEXT("[DONE]"))
				{
					DataLines.Add(Data);
				}
			}
		}

		return DataLines.IsEmpty() ? Trimmed : FString::Join(DataLines, LINE_TERMINATOR).TrimStartAndEnd();
	}

	bool DeserializeJsonObjectFromResponse(const FString& Content, TSharedPtr<FJsonObject>& OutObject)
	{
		const FString JsonPayload = ExtractJsonPayloadFromResponse(Content);
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonPayload);
		return FJsonSerializer::Deserialize(Reader, OutObject) && OutObject.IsValid();
	}

	bool ParseToolsListResponse(const FString& Content, int32& OutToolCount, FString& OutMessage)
	{
		TSharedPtr<FJsonObject> RootObject;
		if (!DeserializeJsonObjectFromResponse(Content, RootObject))
		{
			OutMessage = TEXT("tools/list returned non-JSON content.");
			return false;
		}

		const TSharedPtr<FJsonObject>* ErrorObject = nullptr;
		if (RootObject->TryGetObjectField(TEXT("error"), ErrorObject) && ErrorObject && ErrorObject->IsValid())
		{
			FString ErrorMessage;
			(*ErrorObject)->TryGetStringField(TEXT("message"), ErrorMessage);
			OutMessage = ErrorMessage.IsEmpty() ? TEXT("tools/list returned a JSON-RPC error.") : ErrorMessage;
			return false;
		}

		const TSharedPtr<FJsonObject>* ResultObject = nullptr;
		if (!RootObject->TryGetObjectField(TEXT("result"), ResultObject) || !ResultObject || !ResultObject->IsValid())
		{
			OutMessage = TEXT("tools/list response did not contain a result object.");
			return false;
		}

		const TArray<TSharedPtr<FJsonValue>>* ToolsArray = nullptr;
		if (!(*ResultObject)->TryGetArrayField(TEXT("tools"), ToolsArray))
		{
			OutMessage = TEXT("tools/list response did not contain a tools array.");
			return false;
		}

		OutToolCount = ToolsArray->Num();
		OutMessage = FString::Printf(TEXT("tools/list reachable with %d advertised tools."), OutToolCount);
		return true;
	}

	bool ExtractToolNamesFromToolsList(const FString& Content, TArray<FString>& OutToolNames, FString& OutMessage)
	{
		TSharedPtr<FJsonObject> RootObject;
		if (!DeserializeJsonObjectFromResponse(Content, RootObject))
		{
			OutMessage = TEXT("tools/list returned non-JSON content.");
			return false;
		}

		const TSharedPtr<FJsonObject>* ErrorObject = nullptr;
		if (RootObject->TryGetObjectField(TEXT("error"), ErrorObject) && ErrorObject && ErrorObject->IsValid())
		{
			FString ErrorMessage;
			(*ErrorObject)->TryGetStringField(TEXT("message"), ErrorMessage);
			OutMessage = ErrorMessage.IsEmpty() ? TEXT("tools/list returned a JSON-RPC error.") : ErrorMessage;
			return false;
		}

		const TSharedPtr<FJsonObject>* ResultObject = nullptr;
		if (!RootObject->TryGetObjectField(TEXT("result"), ResultObject) || !ResultObject || !ResultObject->IsValid())
		{
			OutMessage = TEXT("tools/list response did not contain a result object.");
			return false;
		}

		const TArray<TSharedPtr<FJsonValue>>* ToolsArray = nullptr;
		if (!(*ResultObject)->TryGetArrayField(TEXT("tools"), ToolsArray))
		{
			OutMessage = TEXT("tools/list response did not contain a tools array.");
			return false;
		}

		for (const TSharedPtr<FJsonValue>& ToolValue : *ToolsArray)
		{
			const TSharedPtr<FJsonObject> ToolObject = ToolValue.IsValid() ? ToolValue->AsObject() : nullptr;
			FString ToolName;
			if (ToolObject.IsValid() && ToolObject->TryGetStringField(TEXT("name"), ToolName) && !ToolName.IsEmpty())
			{
				OutToolNames.Add(ToolName);
			}
		}

		OutMessage = FString::Printf(TEXT("tools/list returned %d advertised tools."), OutToolNames.Num());
		return true;
	}

	FString LimitToolDialogText(const FString& Text)
	{
		constexpr int32 MaxChars = 60000;
		if (Text.Len() <= MaxChars)
		{
			return Text;
		}
		return Text.Left(MaxChars) + LINE_TERMINATOR + TEXT("... truncated for the UI. Use the external MCP client for the full schema.");
	}

	FString BuildToolsListDetails(const FString& Content, TArray<FString>& OutToolNames)
	{
		FString Message;
		if (!ExtractToolNamesFromToolsList(Content, OutToolNames, Message))
		{
			return FString::Printf(TEXT("tools/list failed: %s"), *Message);
		}

		FString Details = FString::Printf(TEXT("%s%s"), *Message, LINE_TERMINATOR);
		if (OutToolNames.IsEmpty())
		{
			return Details + TEXT("No tools were advertised.");
		}

		Details += LINE_TERMINATOR;
		for (const FString& ToolName : OutToolNames)
		{
			Details += FString::Printf(TEXT("- %s%s"), *ToolName, LINE_TERMINATOR);
		}
		if (OutToolNames.Contains(TEXT("list_toolsets")))
		{
			Details += LINE_TERMINATOR TEXT("Tool-search mode is active. HyperAIStudio does not expand toolsets here because those calls run on the Unreal editor thread; use an external agent when you intentionally need live tool discovery.");
		}
		return Details;
	}

	FString ExtractNegotiatedProtocolVersion(const FString& Content)
	{
		TSharedPtr<FJsonObject> RootObject;
		if (!DeserializeJsonObjectFromResponse(Content, RootObject))
		{
			return FString();
		}

		const TSharedPtr<FJsonObject>* ResultObject = nullptr;
		if (!RootObject->TryGetObjectField(TEXT("result"), ResultObject) || !ResultObject || !ResultObject->IsValid())
		{
			return FString();
		}

		FString ProtocolVersion;
		(*ResultObject)->TryGetStringField(TEXT("protocolVersion"), ProtocolVersion);
		return ProtocolVersion;
	}

	void DeleteMcpSession(const FString& Endpoint, const FString& SessionId)
	{
		if (SessionId.IsEmpty())
		{
			return;
		}

		TSharedRef<IHttpRequest> DeleteRequest = FHttpModule::Get().CreateRequest();
		DeleteRequest->SetURL(Endpoint);
		DeleteRequest->SetVerb(TEXT("DELETE"));
		DeleteRequest->SetHeader(TEXT("Mcp-Session-Id"), SessionId);
		DeleteRequest->ProcessRequest();
	}

	FString QuotePowerShellSingle(const FString& Value)
	{
		FString Escaped = Value;
		Escaped.ReplaceInline(TEXT("'"), TEXT("''"));
		return FString::Printf(TEXT("'%s'"), *Escaped);
	}

	FString QuoteCommandLineDouble(const FString& Value)
	{
		FString Escaped = Value;
		Escaped.ReplaceInline(TEXT("\""), TEXT("\\\""));
		return FString::Printf(TEXT("\"%s\""), *Escaped);
	}

	FString ResolvePowerShellPath()
	{
		FString PowerShellPath;
#if PLATFORM_WINDOWS
		const FString SystemRoot = FPlatformMisc::GetEnvironmentVariable(TEXT("SystemRoot"));
		if (!SystemRoot.IsEmpty())
		{
			const FString SystemPowerShellPath = FPaths::Combine(SystemRoot, TEXT("System32"), TEXT("WindowsPowerShell"), TEXT("v1.0"), TEXT("powershell.exe"));
			if (FPaths::FileExists(SystemPowerShellPath))
			{
				PowerShellPath = SystemPowerShellPath;
			}
		}
#endif
		if (PowerShellPath.IsEmpty())
		{
			PowerShellPath = TEXT("powershell.exe");
		}
		return PowerShellPath;
	}

	bool TryGetUnsupportedCodexServiceTierValue(const FString& ConfigText, FString& OutValue)
	{
		TArray<FString> Lines;
		ConfigText.ParseIntoArrayLines(Lines, false);

		for (const FString& Line : Lines)
		{
			const FString TrimmedLine = Line.TrimStartAndEnd();
			if (TrimmedLine.IsEmpty() || TrimmedLine.StartsWith(TEXT("#")))
			{
				continue;
			}

			constexpr int32 KeyLength = 12; // service_tier
			if (!TrimmedLine.StartsWith(TEXT("service_tier"), ESearchCase::IgnoreCase))
			{
				continue;
			}

			if (TrimmedLine.Len() > KeyLength)
			{
				const TCHAR NextChar = TrimmedLine[KeyLength];
				if (NextChar != TEXT('=') && NextChar != TEXT(' ') && NextChar != TEXT('\t'))
				{
					continue;
				}
			}

			int32 EqualsIndex = INDEX_NONE;
			if (!TrimmedLine.FindChar(TEXT('='), EqualsIndex))
			{
				continue;
			}

			FString Value = TrimmedLine.Mid(EqualsIndex + 1).TrimStartAndEnd();
			int32 CommentIndex = INDEX_NONE;
			if (Value.FindChar(TEXT('#'), CommentIndex))
			{
				Value = Value.Left(CommentIndex).TrimStartAndEnd();
			}

			if (Value.Len() >= 2
				&& ((Value.StartsWith(TEXT("\"")) && Value.EndsWith(TEXT("\"")))
					|| (Value.StartsWith(TEXT("'")) && Value.EndsWith(TEXT("'")))))
			{
				Value = Value.Mid(1, Value.Len() - 2).TrimStartAndEnd();
			}

			if (!Value.IsEmpty()
				&& !Value.Equals(TEXT("fast"), ESearchCase::IgnoreCase)
				&& !Value.Equals(TEXT("flex"), ESearchCase::IgnoreCase))
			{
				OutValue = Value;
				return true;
			}
		}

		return false;
	}

	FString FindUnsupportedCodexServiceTierConfig()
	{
		const FString IgnoreValue = FPlatformMisc::GetEnvironmentVariable(TEXT("HYPERAISTUDIO_IGNORE_CODEX_CONFIG"));
		if (IgnoreValue == TEXT("1") || IgnoreValue.Equals(TEXT("true"), ESearchCase::IgnoreCase))
		{
			return FString();
		}

		TArray<FString> CandidatePaths;
		auto AddCandidate = [&CandidatePaths](const FString& CandidatePath)
		{
			if (CandidatePath.IsEmpty())
			{
				return;
			}

			const FString FullPath = FPaths::ConvertRelativePathToFull(CandidatePath);
			if (!CandidatePaths.Contains(FullPath))
			{
				CandidatePaths.Add(FullPath);
			}
		};

		AddCandidate(FPaths::Combine(FHyperAIStudioService::GetProjectRoot(), TEXT(".codex"), TEXT("config.toml")));

		const FString CodexHome = FPlatformMisc::GetEnvironmentVariable(TEXT("CODEX_HOME"));
		if (!CodexHome.IsEmpty())
		{
			AddCandidate(FPaths::Combine(CodexHome, TEXT("config.toml")));
		}

		const FString UserProfile = FPlatformMisc::GetEnvironmentVariable(TEXT("USERPROFILE"));
		if (!UserProfile.IsEmpty())
		{
			AddCandidate(FPaths::Combine(UserProfile, TEXT(".codex"), TEXT("config.toml")));
		}

		const FString Home = FPlatformMisc::GetEnvironmentVariable(TEXT("HOME"));
		if (!Home.IsEmpty())
		{
			AddCandidate(FPaths::Combine(Home, TEXT(".codex"), TEXT("config.toml")));
		}

		AddCandidate(FPaths::Combine(FPlatformProcess::UserDir(), TEXT(".codex"), TEXT("config.toml")));

		for (const FString& CandidatePath : CandidatePaths)
		{
			FString ConfigText;
			if (!FFileHelper::LoadFileToString(ConfigText, *CandidatePath))
			{
				continue;
			}

			FString UnsupportedValue;
			if (TryGetUnsupportedCodexServiceTierValue(ConfigText, UnsupportedValue))
			{
				return CandidatePath;
			}
		}

		return FString();
	}

	FString SanitizeFileNamePart(const FString& Value, const FString& Fallback)
	{
		FString Result;
		const FString Source = Value.IsEmpty() ? Fallback : Value;
		for (const TCHAR Ch : Source.ToLower())
		{
			if ((Ch >= TEXT('a') && Ch <= TEXT('z')) || (Ch >= TEXT('0') && Ch <= TEXT('9')) || Ch == TEXT('-') || Ch == TEXT('_'))
			{
				Result.AppendChar(Ch);
			}
			else if (Ch == TEXT(' ') || Ch == TEXT('.') || Ch == TEXT('/'))
			{
				Result.AppendChar(TEXT('-'));
			}
		}
		return Result.IsEmpty() ? Fallback : Result;
	}

	FString NormalizeAgentName(const FString& AgentName, const UHyperAIStudioSettings* Settings)
	{
		if (!AgentName.IsEmpty())
		{
			return AgentName;
		}
		if (Settings && !Settings->PreferredAgent.IsEmpty())
		{
			return Settings->PreferredAgent;
		}
		return TEXT("Codex");
	}

	FString GetProjectDisplayName()
	{
		const FString ProjectFile = FPaths::GetProjectFilePath();
		if (!ProjectFile.IsEmpty())
		{
			return FPaths::GetBaseFilename(ProjectFile);
		}
		return FApp::GetProjectName();
	}

	FString RelativeToProject(const FString& ProjectRoot, const FString& AbsolutePath)
	{
		FString RelativePath = AbsolutePath;
		FPaths::MakePathRelativeTo(RelativePath, *ProjectRoot);
		return RelativePath;
	}

	FString GetBlueprintNodeTitle(const UEdGraphNode* Node)
	{
		if (!Node)
		{
			return FString();
		}

		const FString Title = Node->GetNodeTitle(ENodeTitleType::ListView).ToString();
		return Title.IsEmpty() ? Node->GetName() : Title;
	}

	TArray<const UEdGraphNode*> CollectBlueprintContextNodes(const UEdGraph* Graph, const UEdGraphNode* ContextNode)
	{
		TArray<const UEdGraphNode*> Nodes;
		const UEdGraph* ContextGraph = Graph ? Graph : (ContextNode ? ContextNode->GetGraph() : nullptr);

		if (ContextGraph)
		{
			if (TSharedPtr<SGraphEditor> GraphEditor = SGraphEditor::FindGraphEditorForGraph(ContextGraph))
			{
				const FGraphPanelSelectionSet& Selection = GraphEditor->GetSelectedNodes();
				for (UObject* SelectedObject : Selection)
				{
					const UEdGraphNode* SelectedNode = Cast<UEdGraphNode>(SelectedObject);
					if (SelectedNode && SelectedNode->GetGraph() == ContextGraph)
					{
						Nodes.AddUnique(SelectedNode);
					}
				}
			}
		}

		if (ContextNode && (!ContextGraph || ContextNode->GetGraph() == ContextGraph))
		{
			Nodes.AddUnique(ContextNode);
		}

		Nodes.Sort([](const UEdGraphNode& Left, const UEdGraphNode& Right)
		{
			if (Left.NodePosY == Right.NodePosY)
			{
				return Left.NodePosX < Right.NodePosX;
			}
			return Left.NodePosY < Right.NodePosY;
		});

		return Nodes;
	}

	void AddBlueprintNodesToContext(const TSharedRef<FJsonObject>& Root, const UEdGraph* Graph, const UEdGraphNode* ContextNode)
	{
		const UEdGraph* ContextGraph = Graph ? Graph : (ContextNode ? ContextNode->GetGraph() : nullptr);
		TArray<TSharedPtr<FJsonValue>> NodeValues;

		if (ContextGraph)
		{
			TSharedRef<FJsonObject> GraphObject = MakeShared<FJsonObject>();
			GraphObject->SetStringField(TEXT("name"), ContextGraph->GetName());
			GraphObject->SetStringField(TEXT("path"), ContextGraph->GetPathName());
			if (const UBlueprint* Blueprint = FBlueprintEditorUtils::FindBlueprintForGraph(ContextGraph))
			{
				GraphObject->SetStringField(TEXT("blueprintName"), Blueprint->GetName());
				GraphObject->SetStringField(TEXT("blueprintPath"), Blueprint->GetPathName());
			}
			Root->SetObjectField(TEXT("blueprintGraph"), GraphObject);
		}

		for (const UEdGraphNode* Node : CollectBlueprintContextNodes(ContextGraph, ContextNode))
		{
			if (!Node)
			{
				continue;
			}

			TSharedRef<FJsonObject> NodeObject = MakeShared<FJsonObject>();
			NodeObject->SetStringField(TEXT("name"), Node->GetName());
			NodeObject->SetStringField(TEXT("title"), GetBlueprintNodeTitle(Node));
			NodeObject->SetStringField(TEXT("class"), Node->GetClass() ? Node->GetClass()->GetName() : FString());
			NodeObject->SetStringField(TEXT("path"), Node->GetPathName());
			NodeObject->SetStringField(TEXT("guid"), Node->NodeGuid.ToString());
			NodeObject->SetStringField(TEXT("comment"), Node->NodeComment);
			NodeObject->SetNumberField(TEXT("x"), Node->NodePosX);
			NodeObject->SetNumberField(TEXT("y"), Node->NodePosY);
			NodeObject->SetNumberField(TEXT("width"), Node->NodeWidth);
			NodeObject->SetNumberField(TEXT("height"), Node->NodeHeight);
			NodeObject->SetBoolField(TEXT("isCommentNode"), Node->IsA<UEdGraphNode_Comment>());

			TArray<TSharedPtr<FJsonValue>> PinValues;
			for (const UEdGraphPin* Pin : Node->Pins)
			{
				if (!Pin)
				{
					continue;
				}

				TSharedRef<FJsonObject> PinObject = MakeShared<FJsonObject>();
				PinObject->SetStringField(TEXT("name"), Pin->PinName.ToString());
				PinObject->SetStringField(TEXT("direction"), Pin->Direction == EGPD_Input ? TEXT("Input") : TEXT("Output"));
				PinObject->SetStringField(TEXT("category"), Pin->PinType.PinCategory.ToString());
				PinObject->SetStringField(TEXT("subCategory"), Pin->PinType.PinSubCategory.ToString());
				PinObject->SetStringField(TEXT("defaultValue"), Pin->DefaultValue);
				PinObject->SetNumberField(TEXT("linkedTo"), Pin->LinkedTo.Num());
				PinValues.Add(MakeShared<FJsonValueObject>(PinObject));
			}
			NodeObject->SetArrayField(TEXT("pins"), PinValues);

			NodeValues.Add(MakeShared<FJsonValueObject>(NodeObject));
		}

		Root->SetArrayField(TEXT("selectedBlueprintNodes"), NodeValues);
		Root->SetNumberField(TEXT("selectedBlueprintNodeCount"), NodeValues.Num());
	}

	int32 EstimateNodeWidth(const UEdGraphNode* Node)
	{
		return Node && Node->NodeWidth > 0 ? Node->NodeWidth : 280;
	}

	int32 EstimateNodeHeight(const UEdGraphNode* Node)
	{
		return Node && Node->NodeHeight > 0 ? Node->NodeHeight : FMath::Clamp(96 + (Node ? Node->Pins.Num() * 14 : 0), 120, 360);
	}

	FString BuildAutoCommentText(const TArray<const UEdGraphNode*>& Nodes)
	{
		if (Nodes.Num() == 0)
		{
			return TEXT("Blueprint logic");
		}

		TArray<FString> Titles;
		for (const UEdGraphNode* Node : Nodes)
		{
			const FString Title = GetBlueprintNodeTitle(Node).TrimStartAndEnd();
			if (!Title.IsEmpty())
			{
				Titles.AddUnique(Title);
			}
			if (Titles.Num() >= 3)
			{
				break;
			}
		}

		if (Titles.Num() == 0)
		{
			return FString::Printf(TEXT("Blueprint logic (%d nodes)"), Nodes.Num());
		}

		return FString::Printf(TEXT("%s%s"),
			*FString::Join(Titles, TEXT(" -> ")),
			Nodes.Num() > Titles.Num() ? *FString::Printf(TEXT(" + %d more"), Nodes.Num() - Titles.Num()) : TEXT(""));
	}

	void AddAssetDataToContext(const TSharedRef<FJsonObject>& Root, const TArray<FAssetData>& Assets)
	{
		TArray<TSharedPtr<FJsonValue>> AssetValues;
		for (const FAssetData& Asset : Assets)
		{
			if (!Asset.IsValid())
			{
				continue;
			}

			TSharedRef<FJsonObject> AssetObject = MakeShared<FJsonObject>();
			AssetObject->SetStringField(TEXT("assetName"), Asset.AssetName.ToString());
			AssetObject->SetStringField(TEXT("assetClass"), Asset.AssetClassPath.ToString());
			AssetObject->SetStringField(TEXT("packageName"), Asset.PackageName.ToString());
			AssetObject->SetStringField(TEXT("objectPath"), Asset.GetObjectPathString());
			AssetValues.Add(MakeShared<FJsonValueObject>(AssetObject));
		}
		Root->SetArrayField(TEXT("selectedAssets"), AssetValues);
	}

	TSharedRef<FJsonObject> CaptureContextObject(
		const FString& ProjectRoot,
		const FString& Endpoint,
		const FString& AgentName,
		const FString& Intent,
		const UEdGraph* BlueprintGraph,
		const UEdGraphNode* BlueprintNode,
		const TArray<FAssetData>* ExplicitSelectedAssets = nullptr)
	{
		TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
		Root->SetStringField(TEXT("generatedAt"), FDateTime::UtcNow().ToIso8601());
		Root->SetStringField(TEXT("projectRoot"), ProjectRoot);
		Root->SetStringField(TEXT("projectFile"), FPaths::ConvertRelativePathToFull(FPaths::GetProjectFilePath()));
		Root->SetStringField(TEXT("endpoint"), Endpoint);
		Root->SetStringField(TEXT("agentName"), AgentName);
		Root->SetStringField(TEXT("intent"), Intent);

		if (GEditor)
		{
			if (UWorld* World = GEditor->GetEditorWorldContext().World())
			{
				Root->SetStringField(TEXT("currentMap"), World->GetMapName());
				Root->SetStringField(TEXT("worldPath"), World->GetPathName());
			}

			TArray<TSharedPtr<FJsonValue>> ActorValues;
			if (USelection* SelectedActors = GEditor->GetSelectedActors())
			{
				for (FSelectionIterator It(*SelectedActors); It; ++It)
				{
					if (const AActor* Actor = Cast<AActor>(*It))
					{
						TSharedRef<FJsonObject> ActorObject = MakeShared<FJsonObject>();
						ActorObject->SetStringField(TEXT("name"), Actor->GetName());
						ActorObject->SetStringField(TEXT("label"), Actor->GetActorLabel());
						ActorObject->SetStringField(TEXT("class"), Actor->GetClass() ? Actor->GetClass()->GetName() : FString());
						ActorObject->SetStringField(TEXT("path"), Actor->GetPathName());
						const FVector Location = Actor->GetActorLocation();
						ActorObject->SetStringField(TEXT("location"), FString::Printf(TEXT("%.2f, %.2f, %.2f"), Location.X, Location.Y, Location.Z));
						ActorValues.Add(MakeShared<FJsonValueObject>(ActorObject));
					}
				}
			}
			Root->SetArrayField(TEXT("selectedActors"), ActorValues);
		}

		if (ExplicitSelectedAssets)
		{
			AddAssetDataToContext(Root, *ExplicitSelectedAssets);
		}
		else
		{
			TArray<FAssetData> SelectedAssets;
			if (FContentBrowserModule* ContentBrowserModule = FModuleManager::Get().LoadModulePtr<FContentBrowserModule>(TEXT("ContentBrowser")))
			{
				ContentBrowserModule->Get().GetSelectedAssets(SelectedAssets);
			}
			AddAssetDataToContext(Root, SelectedAssets);
		}

		AddBlueprintNodesToContext(Root, BlueprintGraph, BlueprintNode);

		return Root;
	}

	FString BuildContextMarkdown(const TSharedRef<FJsonObject>& Context)
	{
		FString Markdown;
		Markdown += TEXT("# HyperAIStudio Context") LINE_TERMINATOR LINE_TERMINATOR;
		Markdown += FString::Printf(TEXT("- Project root: `%s`%s"), *Context->GetStringField(TEXT("projectRoot")), LINE_TERMINATOR);
		Markdown += FString::Printf(TEXT("- Project file: `%s`%s"), *Context->GetStringField(TEXT("projectFile")), LINE_TERMINATOR);
		Markdown += FString::Printf(TEXT("- Unreal MCP endpoint: `%s`%s"), *Context->GetStringField(TEXT("endpoint")), LINE_TERMINATOR);
		Markdown += FString::Printf(TEXT("- Target agent: `%s`%s"), *Context->GetStringField(TEXT("agentName")), LINE_TERMINATOR);
		Markdown += FString::Printf(TEXT("- Intent: %s%s"), *Context->GetStringField(TEXT("intent")), LINE_TERMINATOR);

		FString CurrentMap;
		if (Context->TryGetStringField(TEXT("currentMap"), CurrentMap))
		{
			Markdown += FString::Printf(TEXT("- Current map: `%s`%s"), *CurrentMap, LINE_TERMINATOR);
		}

		Markdown += LINE_TERMINATOR TEXT("## Selected Actors") LINE_TERMINATOR LINE_TERMINATOR;
		const TArray<TSharedPtr<FJsonValue>>* Actors = nullptr;
		if (Context->TryGetArrayField(TEXT("selectedActors"), Actors) && Actors && Actors->Num() > 0)
		{
			for (const TSharedPtr<FJsonValue>& ActorValue : *Actors)
			{
				const TSharedPtr<FJsonObject> Actor = ActorValue.IsValid() ? ActorValue->AsObject() : nullptr;
				if (Actor.IsValid())
				{
					Markdown += FString::Printf(TEXT("- `%s` (%s) path `%s` at %s%s"),
						*Actor->GetStringField(TEXT("label")),
						*Actor->GetStringField(TEXT("class")),
						*Actor->GetStringField(TEXT("path")),
						*Actor->GetStringField(TEXT("location")),
						LINE_TERMINATOR);
				}
			}
		}
		else
		{
			Markdown += TEXT("- No actors selected.") LINE_TERMINATOR;
		}

		Markdown += LINE_TERMINATOR TEXT("## Selected Assets") LINE_TERMINATOR LINE_TERMINATOR;
		const TArray<TSharedPtr<FJsonValue>>* Assets = nullptr;
		if (Context->TryGetArrayField(TEXT("selectedAssets"), Assets) && Assets && Assets->Num() > 0)
		{
			for (const TSharedPtr<FJsonValue>& AssetValue : *Assets)
			{
				const TSharedPtr<FJsonObject> Asset = AssetValue.IsValid() ? AssetValue->AsObject() : nullptr;
				if (Asset.IsValid())
				{
					Markdown += FString::Printf(TEXT("- `%s` (%s) package `%s`%s"),
						*Asset->GetStringField(TEXT("assetName")),
						*Asset->GetStringField(TEXT("assetClass")),
						*Asset->GetStringField(TEXT("packageName")),
						LINE_TERMINATOR);
				}
			}
		}
		else
		{
			Markdown += TEXT("- No assets selected.") LINE_TERMINATOR;
		}

		Markdown += LINE_TERMINATOR TEXT("## Selected Blueprint Nodes") LINE_TERMINATOR LINE_TERMINATOR;
		const TArray<TSharedPtr<FJsonValue>>* BlueprintNodes = nullptr;
		if (Context->TryGetArrayField(TEXT("selectedBlueprintNodes"), BlueprintNodes) && BlueprintNodes && BlueprintNodes->Num() > 0)
		{
			FString GraphPath;
			const TSharedPtr<FJsonObject>* GraphObject = nullptr;
			if (Context->TryGetObjectField(TEXT("blueprintGraph"), GraphObject) && GraphObject && GraphObject->IsValid())
			{
				(*GraphObject)->TryGetStringField(TEXT("path"), GraphPath);
			}
			if (!GraphPath.IsEmpty())
			{
				Markdown += FString::Printf(TEXT("- Graph: `%s`%s"), *GraphPath, LINE_TERMINATOR);
			}

			for (const TSharedPtr<FJsonValue>& NodeValue : *BlueprintNodes)
			{
				const TSharedPtr<FJsonObject> Node = NodeValue.IsValid() ? NodeValue->AsObject() : nullptr;
				if (Node.IsValid())
				{
					Markdown += FString::Printf(TEXT("- `%s` (%s) at %d,%d%s"),
						*Node->GetStringField(TEXT("title")),
						*Node->GetStringField(TEXT("class")),
						static_cast<int32>(Node->GetNumberField(TEXT("x"))),
						static_cast<int32>(Node->GetNumberField(TEXT("y"))),
						LINE_TERMINATOR);
				}
			}
		}
		else
		{
			Markdown += TEXT("- No Blueprint graph nodes selected or no graph context was available.") LINE_TERMINATOR;
		}

		return Markdown;
	}

	bool HasSelectionContext(const TSharedRef<FJsonObject>& Context)
	{
		const TArray<TSharedPtr<FJsonValue>>* Actors = nullptr;
		if (Context->TryGetArrayField(TEXT("selectedActors"), Actors) && Actors && Actors->Num() > 0)
		{
			return true;
		}

		const TArray<TSharedPtr<FJsonValue>>* Assets = nullptr;
		if (Context->TryGetArrayField(TEXT("selectedAssets"), Assets) && Assets && Assets->Num() > 0)
		{
			return true;
		}

		const TArray<TSharedPtr<FJsonValue>>* BlueprintNodes = nullptr;
		return Context->TryGetArrayField(TEXT("selectedBlueprintNodes"), BlueprintNodes) && BlueprintNodes && BlueprintNodes->Num() > 0;
	}

	FString GetInstructionFileForAgent(const FString& AgentName)
	{
		return AgentName.Contains(TEXT("Claude"), ESearchCase::IgnoreCase)
			? FString(TEXT("CLAUDE.md"))
			: FString(TEXT("AGENTS.md"));
	}

	FString BuildAgentPrompt(const FString& Intent, const FString& AgentName, const FString& ProjectRoot, const FString& Endpoint, const FString& ContextMarkdownPath, const FString& ContextJsonPath, bool bIncludeContextFiles)
	{
		FString TrimmedIntent = Intent;
		TrimmedIntent.TrimStartAndEndInline();
		if (TrimmedIntent.IsEmpty())
		{
			TrimmedIntent = FString::Printf(TEXT("Say you are connected to %s and ready, then wait for my task."), *GetProjectDisplayName());
		}

		FString Prompt;
		Prompt += TEXT("HyperAIStudio Unreal MCP session") LINE_TERMINATOR LINE_TERMINATOR;
		Prompt += TEXT("Task:") LINE_TERMINATOR;
		Prompt += TrimmedIntent + LINE_TERMINATOR LINE_TERMINATOR;
		Prompt += TEXT("Project:") LINE_TERMINATOR;
		Prompt += FString::Printf(TEXT("- Root: `%s`%s"), *ProjectRoot, LINE_TERMINATOR);
		Prompt += FString::Printf(TEXT("- Read `%s` from this working directory before acting.%s"), *GetInstructionFileForAgent(AgentName), LINE_TERMINATOR);
		Prompt += FString::Printf(TEXT("- Agent: `%s`%s"), *AgentName, LINE_TERMINATOR);
		Prompt += FString::Printf(TEXT("- MCP server: `unreal-mcp` is already configured at `%s`%s"), *Endpoint, LINE_TERMINATOR);
		if (bIncludeContextFiles)
		{
			Prompt += FString::Printf(TEXT("- Context markdown: `%s`%s"), *ContextMarkdownPath, LINE_TERMINATOR);
			Prompt += FString::Printf(TEXT("- Context JSON: `%s`%s"), *ContextJsonPath, LINE_TERMINATOR);
		}
		else
		{
			Prompt += TEXT("- Context files: none attached.") LINE_TERMINATOR;
		}
		Prompt += LINE_TERMINATOR;
		Prompt += TEXT("Rules:") LINE_TERMINATOR;
		Prompt += TEXT("- Do not run setup, connection checks, or tool discovery before answering.") LINE_TERMINATOR;
		Prompt += TEXT("- For current level/name questions, call `editor_toolset.toolsets.scene.SceneTools.get_current_level` through `call_tool` directly.") LINE_TERMINATOR;
		Prompt += TEXT("- If a direct MCP call fails because Unreal is disconnected, run `.hyperai/Start-HyperAIStudioEditor.ps1`, then `.hyperai/Wait-HyperAIStudioMCP.ps1 -TimeoutSeconds 90`.") LINE_TERMINATOR;
		if (bIncludeContextFiles)
		{
			Prompt += TEXT("- Read the referenced context files before acting.") LINE_TERMINATOR;
		}
		Prompt += TEXT("- Use one Unreal MCP call at a time.") LINE_TERMINATOR;
		return Prompt;
	}

	FString BuildQuickConnectPrompt(const FString& ProjectRoot, const FString& Endpoint, const FString& AgentName)
	{
		return FString::Printf(
			TEXT("Project: `%s`%s")
			TEXT("Read `%s` from this working directory before acting.%s")
			TEXT("Unreal MCP: `unreal-mcp` at `%s`%s")
			TEXT("Use native MCP only; no PowerShell/HTTP fallback. Say connected and ready, then wait."),
			*ProjectRoot,
			LINE_TERMINATOR,
			*GetInstructionFileForAgent(AgentName),
			LINE_TERMINATOR,
			*Endpoint,
			LINE_TERMINATOR);
	}

	bool WriteQuickPromptPackageFiles(
		const FString& ProjectRoot,
		const FString& ResolvedAgentName,
		const FString& PromptText,
		FHyperAIStudioPromptPackage& OutPackage,
		FText& OutMessage)
	{
		const FString Timestamp = FDateTime::UtcNow().ToString(TEXT("%Y%m%d-%H%M%S"));
		const FString AgentSlug = SanitizeFileNamePart(ResolvedAgentName, TEXT("agent"));
		const FString PromptDir = FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("prompts"));
		IFileManager::Get().MakeDirectory(*PromptDir, true);

		const FString PromptPath = FPaths::Combine(PromptDir, FString::Printf(TEXT("hyperai-%s-connect-%s-prompt.md"), *AgentSlug, *Timestamp));
		if (!WriteFileIfChanged(PromptPath, PromptText))
		{
			OutMessage = FText::FromString(TEXT("Could not write HyperAIStudio prompt file."));
			return false;
		}

		const FString SendScript = FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("Send-HyperAIStudioPrompt.ps1"));
		OutPackage.bSuccess = true;
		OutPackage.AgentName = ResolvedAgentName;
		OutPackage.PromptText = PromptText;
		OutPackage.PromptPath = PromptPath;
		OutPackage.TerminalCommand = FString::Printf(TEXT("powershell -ExecutionPolicy Bypass -File %s -Agent %s -PromptFile %s"),
			*QuotePowerShellSingle(SendScript),
			*QuotePowerShellSingle(ResolvedAgentName),
			*QuotePowerShellSingle(PromptPath));
		OutPackage.Message = FString::Printf(TEXT("Quick prompt ready for %s."), *ResolvedAgentName);
		OutMessage = FText::FromString(OutPackage.Message);
		return true;
	}

	bool WritePromptPackageFiles(
		const FString& ProjectRoot,
		const FString& Endpoint,
		const FString& ResolvedAgentName,
		const FString& Intent,
		const TSharedRef<FJsonObject>& Context,
		FHyperAIStudioPromptPackage& OutPackage,
		FText& OutMessage)
	{
		const FString Timestamp = FDateTime::UtcNow().ToString(TEXT("%Y%m%d-%H%M%S"));
		const FString AgentSlug = SanitizeFileNamePart(ResolvedAgentName, TEXT("agent"));
		const FString PromptDir = FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("prompts"));
		IFileManager::Get().MakeDirectory(*PromptDir, true);

		const FString BaseName = FString::Printf(TEXT("hyperai-%s-%s"), *AgentSlug, *Timestamp);
		const FString PromptPath = FPaths::Combine(PromptDir, BaseName + TEXT("-prompt.md"));
		const bool bIncludeContextFiles = HasSelectionContext(Context);
		FString ContextJsonPath;
		FString ContextMarkdownPath;

		if (bIncludeContextFiles)
		{
			const FString ContextDir = FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("context"));
			IFileManager::Get().MakeDirectory(*ContextDir, true);

			ContextJsonPath = FPaths::Combine(ContextDir, BaseName + TEXT(".json"));
			ContextMarkdownPath = FPaths::Combine(ContextDir, BaseName + TEXT(".md"));
			if (!SerializeJsonToFile(ContextJsonPath, Context))
			{
				OutMessage = FText::FromString(TEXT("Could not write HyperAIStudio context JSON."));
				return false;
			}

			const FString ContextMarkdown = BuildContextMarkdown(Context);
			if (!WriteFileIfChanged(ContextMarkdownPath, ContextMarkdown))
			{
				OutMessage = FText::FromString(TEXT("Could not write HyperAIStudio context markdown."));
				return false;
			}
		}

		const FString PromptText = BuildAgentPrompt(
			Intent,
			ResolvedAgentName,
			ProjectRoot,
			Endpoint,
			ContextMarkdownPath,
			ContextJsonPath,
			bIncludeContextFiles);

		if (!WriteFileIfChanged(PromptPath, PromptText))
		{
			OutMessage = FText::FromString(TEXT("Could not write HyperAIStudio prompt file."));
			return false;
		}

		const FString SendScript = FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("Send-HyperAIStudioPrompt.ps1"));
		OutPackage.bSuccess = true;
		OutPackage.AgentName = ResolvedAgentName;
		OutPackage.PromptText = PromptText;
		OutPackage.PromptPath = PromptPath;
		if (bIncludeContextFiles)
		{
			OutPackage.ContextJsonPath = ContextJsonPath;
			OutPackage.ContextMarkdownPath = ContextMarkdownPath;
		}
		OutPackage.TerminalCommand = FString::Printf(TEXT("powershell -ExecutionPolicy Bypass -File %s -Agent %s -PromptFile %s"),
			*QuotePowerShellSingle(SendScript),
			*QuotePowerShellSingle(ResolvedAgentName),
			*QuotePowerShellSingle(PromptPath));
		OutPackage.Message = FString::Printf(TEXT("Prompt package ready for %s."), *ResolvedAgentName);
		OutMessage = FText::FromString(OutPackage.Message);
		return true;
	}
}

FString FHyperAIStudioService::GetProjectRoot()
{
	return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
}

FString FHyperAIStudioService::GetEndpoint(uint32 Port, const FString& UrlPath)
{
	return FString::Printf(TEXT("http://127.0.0.1:%u%s"), Port, *HyperAIStudio::Private::CleanUrlPath(UrlPath));
}

FString FHyperAIStudioService::GetDocumentationUrl()
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	return Settings && !Settings->DocumentationUrl.IsEmpty()
		? Settings->DocumentationUrl
		: FString(TEXT("https://gamesbyhyper.com/docs/project-foundations/hyper-ai-studio/"));
}

FString FHyperAIStudioService::FindUnsupportedCodexServiceTierConfigPath()
{
	return HyperAIStudio::Private::FindUnsupportedCodexServiceTierConfig();
}

FString FHyperAIStudioService::GetCodexTerminalLaunchCommand()
{
	FString CodexPath;
	const FString CodexCommand = FindExecutableOnPath(TEXT("codex"), CodexPath)
		? HyperAIStudio::Private::QuoteCommandLineDouble(CodexPath)
		: FString(TEXT("codex"));
	return FindUnsupportedCodexServiceTierConfigPath().IsEmpty()
		? CodexCommand
		: CodexCommand + TEXT(" -c service_tier=fast");
}

FString FHyperAIStudioService::GetAgentTerminalLaunchCommand(const FString& AgentName)
{
	auto BuildCommand = [](const FString& ExecutableName)
	{
		FString ExecutablePath;
		if (!FHyperAIStudioService::FindExecutableOnPath(ExecutableName, ExecutablePath))
		{
			return ExecutableName;
		}

		if (FPaths::GetExtension(ExecutablePath).Equals(TEXT("ps1"), ESearchCase::IgnoreCase))
		{
			return FString::Printf(TEXT("powershell -NoProfile -ExecutionPolicy Bypass -File %s"),
				*HyperAIStudio::Private::QuoteCommandLineDouble(ExecutablePath));
		}
		return HyperAIStudio::Private::QuoteCommandLineDouble(ExecutablePath);
	};

	if (AgentName.Contains(TEXT("Codex"), ESearchCase::IgnoreCase))
	{
		return GetCodexTerminalLaunchCommand();
	}
	if (AgentName.Contains(TEXT("Claude"), ESearchCase::IgnoreCase))
	{
		return BuildCommand(TEXT("claude"));
	}
	if (AgentName.Contains(TEXT("Gemini"), ESearchCase::IgnoreCase))
	{
		return BuildCommand(TEXT("gemini"));
	}
	return FString();
}

FString FHyperAIStudioService::GetCurrentContextSummary() const
{
	const FHyperAIStudioContextSnapshot Snapshot = GetCurrentContextSnapshot();
	return FString::Printf(
		TEXT("Current handoff context: %d selected actor(s), %d selected Content Browser asset(s), map `%s`. %s"),
		Snapshot.SelectedActorCount,
		Snapshot.SelectedAssetCount,
		*Snapshot.CurrentMap,
		*Snapshot.BlueprintContextHint);
}

FHyperAIStudioContextSnapshot FHyperAIStudioService::GetCurrentContextSnapshot() const
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	const FString ProjectRoot = GetProjectRoot();
	const FString Endpoint = Settings
		? GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath)
		: GetEndpoint(UE::ModelContextProtocol::DefaultServerPort, FString(UE::ModelContextProtocol::DefaultServerUrlPath));
	const FString AgentName = HyperAIStudio::Private::NormalizeAgentName(FString(), Settings);
	const TSharedRef<FJsonObject> Context = HyperAIStudio::Private::CaptureContextObject(
		ProjectRoot,
		Endpoint,
		AgentName,
		TEXT("Summarize current HyperAIStudio context."),
		nullptr,
		nullptr);

	FHyperAIStudioContextSnapshot Snapshot;
	Snapshot.ProjectRoot = ProjectRoot;
	Snapshot.Endpoint = Endpoint;
	Context->TryGetStringField(TEXT("projectFile"), Snapshot.ProjectFile);
	Context->TryGetStringField(TEXT("currentMap"), Snapshot.CurrentMap);
	if (Snapshot.CurrentMap.IsEmpty())
	{
		Snapshot.CurrentMap = TEXT("no editor world");
	}

	const TArray<TSharedPtr<FJsonValue>>* Actors = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* Assets = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* BlueprintNodes = nullptr;
	Context->TryGetArrayField(TEXT("selectedActors"), Actors);
	Context->TryGetArrayField(TEXT("selectedAssets"), Assets);
	Context->TryGetArrayField(TEXT("selectedBlueprintNodes"), BlueprintNodes);

	Snapshot.SelectedActorCount = Actors ? Actors->Num() : 0;
	Snapshot.SelectedAssetCount = Assets ? Assets->Num() : 0;
	Snapshot.SelectedBlueprintNodeCount = BlueprintNodes ? BlueprintNodes->Num() : 0;
	Snapshot.BlueprintContextHint = Snapshot.SelectedBlueprintNodeCount > 0
		? FString::Printf(TEXT("%d selected Blueprint node(s)."), Snapshot.SelectedBlueprintNodeCount)
		: FString(TEXT("Blueprint node context is added from the Blueprint graph right-click menu."));

	return Snapshot;
}

FString FHyperAIStudioService::GetFirstRunPrompt() const
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	const FString Endpoint = Settings
		? GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath)
		: GetEndpoint(UE::ModelContextProtocol::DefaultServerPort, FString(UE::ModelContextProtocol::DefaultServerUrlPath));
	const FString ProjectRoot = GetProjectRoot();

	return FString::Printf(
		TEXT("HyperAIStudio is configured for this Unreal project.%s%s")
		TEXT("Project:%s")
		TEXT("- Root: `%s`%s")
		TEXT("- MCP: `unreal-mcp` at `%s`%s%s")
		TEXT("Agent instructions:%s")
		TEXT("- Codex: `AGENTS.md`%s")
		TEXT("- Claude Code: `CLAUDE.md`%s")
		TEXT("- Other agents: use their generated MCP config from this root.%s%s")
		TEXT("If Unreal is disconnected, run `.hyperai/Start-HyperAIStudioEditor.ps1`, then `.hyperai/Wait-HyperAIStudioMCP.ps1 -TimeoutSeconds 90`. Wait for my task before changing assets."),
		LINE_TERMINATOR, LINE_TERMINATOR,
		LINE_TERMINATOR,
		*ProjectRoot, LINE_TERMINATOR,
		*Endpoint, LINE_TERMINATOR, LINE_TERMINATOR,
		LINE_TERMINATOR,
		LINE_TERMINATOR,
		LINE_TERMINATOR,
		LINE_TERMINATOR, LINE_TERMINATOR);
}

FString FHyperAIStudioService::GetCodexTomlPatch() const
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	const FString Endpoint = Settings
		? GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath)
		: GetEndpoint(UE::ModelContextProtocol::DefaultServerPort, FString(UE::ModelContextProtocol::DefaultServerUrlPath));

	return HyperAIStudio::Private::BuildManagedCodexTomlPatch(Endpoint, Settings);
}

TArray<FString> FHyperAIStudioService::GetRequiredPluginNames()
{
	return {
		TEXT("ModelContextProtocol"),
		TEXT("ToolsetRegistry"),
		TEXT("EditorToolset"),
		TEXT("MCPClientToolset"),
		TEXT("Terminal")
	};
}

bool FHyperAIStudioService::FindExecutableOnPath(const FString& ExecutableName, FString& OutPath)
{
	OutPath.Empty();
	FString CleanExecutableName = ExecutableName;
	CleanExecutableName.TrimStartAndEndInline();
	if (CleanExecutableName.IsEmpty())
	{
		return false;
	}

	if (FPaths::FileExists(CleanExecutableName))
	{
		OutPath = FPaths::ConvertRelativePathToFull(CleanExecutableName);
		return true;
	}

	const FString TestPathValue = FPlatformMisc::GetEnvironmentVariable(TEXT("HYPERAISTUDIO_TEST_PATH"));
	const FString PathValue = TestPathValue.IsEmpty()
		? FPlatformMisc::GetEnvironmentVariable(TEXT("PATH"))
		: TestPathValue;
	TArray<FString> Directories;
	PathValue.ParseIntoArray(Directories, TEXT(";"), true);
#if PLATFORM_WINDOWS
	if (TestPathValue.IsEmpty())
	{
		HyperAIStudio::Private::AppendKnownWindowsExecutableDirectories(Directories);
	}
#endif

	TArray<FString> CandidateNames;
#if PLATFORM_WINDOWS
	if (FPaths::GetExtension(CleanExecutableName).IsEmpty())
	{
		CandidateNames.Add(CleanExecutableName + TEXT(".exe"));
		CandidateNames.Add(CleanExecutableName + TEXT(".cmd"));
		CandidateNames.Add(CleanExecutableName + TEXT(".bat"));
		CandidateNames.Add(CleanExecutableName + TEXT(".ps1"));
	}
#endif
	CandidateNames.Add(CleanExecutableName);

	for (const FString& Directory : Directories)
	{
		FString CleanDirectory = Directory;
		CleanDirectory.TrimStartAndEndInline();
		CleanDirectory = CleanDirectory.TrimQuotes();
		if (CleanDirectory.IsEmpty())
		{
			continue;
		}

		for (const FString& CandidateName : CandidateNames)
		{
			const FString CandidatePath = FPaths::Combine(CleanDirectory, CandidateName);
			if (FPaths::FileExists(CandidatePath))
			{
				OutPath = FPaths::ConvertRelativePathToFull(CandidatePath);
				return true;
			}
		}
	}

	return false;
}

bool FHyperAIStudioService::IsExecutableOnPath(const FString& ExecutableName)
{
	FString FoundPath;
	return FindExecutableOnPath(ExecutableName, FoundPath);
}

TArray<FHyperAIStudioPrerequisiteStatus> FHyperAIStudioService::GetPrerequisites() const
{
	TArray<FHyperAIStudioPrerequisiteStatus> Result;

	for (const FString& PluginName : GetRequiredPluginNames())
	{
		FHyperAIStudioPrerequisiteStatus Entry;
		Entry.Id = PluginName;
		Entry.DisplayName = PluginName;
		Entry.Detail = TEXT("Unreal Editor plugin");
		Entry.bRequired = true;
		Entry.DocumentationUrl = TEXT("https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor");

		const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(PluginName);
		Entry.bAvailable = Plugin.IsValid();
		Entry.bEnabled = Plugin.IsValid() && Plugin->IsEnabled();
		Entry.bCanEnable = Plugin.IsValid() && !Entry.bEnabled;
		Entry.bRestartRequired = Entry.bCanEnable;

		if (!Entry.bAvailable)
		{
			Entry.ActionHint = TEXT("Install an Unreal Engine version that includes this plugin.");
		}
		else if (!Entry.bEnabled)
		{
			Entry.ActionHint = TEXT("Click Enable Required Plugins, then restart the editor.");
		}
		else
		{
			Entry.ActionHint = TEXT("Ready");
		}

		Result.Add(Entry);
	}

	FHyperAIStudioPrerequisiteStatus Codex;
	Codex.Id = TEXT("codex");
	Codex.DisplayName = TEXT("Codex CLI");
	Codex.Detail = TEXT("External agent CLI");
	Codex.bRequired = false;
	const bool bCodexExecutableAvailable = IsExecutableOnPath(TEXT("codex"));
	const FString UnsupportedCodexConfigPath = HyperAIStudio::Private::FindUnsupportedCodexServiceTierConfig();
	Codex.bAvailable = bCodexExecutableAvailable;
	Codex.bEnabled = Codex.bAvailable;
	Codex.bCanEnable = false;
	if (!bCodexExecutableAvailable)
	{
		Codex.ActionHint = TEXT("Codex CLI was not found in Unreal's PATH or common user install folders. Install it, then restart Unreal if it still shows Missing.");
	}
	else if (!UnsupportedCodexConfigPath.IsEmpty())
	{
		Codex.ActionHint = FString::Printf(TEXT("Codex CLI is on PATH, but config `%s` contains an unsupported service_tier value. This Codex version accepts `fast` or `flex`. HyperAIStudio will launch Codex with `-c service_tier=fast`; remove that setting or change it to `fast`/`flex` to stop using the override."), *UnsupportedCodexConfigPath);
	}
	else
	{
		Codex.ActionHint = TEXT("Available on PATH");
	}
	Codex.InstallCommand = TEXT("powershell -ExecutionPolicy Bypass -Command \"irm https://chatgpt.com/codex/install.ps1 | iex\"");
	Codex.DocumentationUrl = TEXT("https://developers.openai.com/codex/quickstart");
	Result.Add(Codex);

	FHyperAIStudioPrerequisiteStatus Claude;
	Claude.Id = TEXT("claude");
	Claude.DisplayName = TEXT("Claude Code CLI");
	Claude.Detail = TEXT("External agent CLI");
	Claude.bRequired = false;
	Claude.bAvailable = IsExecutableOnPath(TEXT("claude"));
	Claude.bEnabled = Claude.bAvailable;
	Claude.bCanEnable = false;
	Claude.ActionHint = Claude.bAvailable ? TEXT("Available on PATH") : TEXT("Claude Code CLI was not found in Unreal's PATH or common user install folders. Install it, then restart Unreal if it still shows Missing.");
	Claude.InstallCommand = TEXT("powershell -ExecutionPolicy Bypass -Command \"irm https://claude.ai/install.ps1 | iex\"");
	Claude.DocumentationUrl = TEXT("https://docs.anthropic.com/en/docs/claude-code/quickstart");
	Result.Add(Claude);

	FHyperAIStudioPrerequisiteStatus Gemini;
	Gemini.Id = TEXT("gemini");
	Gemini.DisplayName = TEXT("Gemini CLI");
	Gemini.Detail = TEXT("External agent CLI");
	Gemini.bRequired = false;
	Gemini.bAvailable = IsExecutableOnPath(TEXT("gemini"));
	Gemini.bEnabled = Gemini.bAvailable;
	Gemini.bCanEnable = false;
	const bool bGeminiInstallerAvailable = IsExecutableOnPath(TEXT("node")) && IsExecutableOnPath(TEXT("npm"));
	Gemini.ActionHint = Gemini.bAvailable
		? TEXT("Available on PATH")
		: (bGeminiInstallerAvailable
			? TEXT("Gemini CLI was not found in Unreal's PATH or common user install folders. Install it, then restart Unreal if it still shows Missing.")
			: TEXT("Gemini CLI install requires Node.js 20+ and npm. Install Node.js LTS first, or click Install to open a visible terminal with the exact blocker."));
	Gemini.InstallCommand = TEXT("npm install -g @google/gemini-cli");
	Gemini.DocumentationUrl = TEXT("https://developers.google.com/gemini-code-assist/docs/gemini-cli");
	Result.Add(Gemini);

	FHyperAIStudioPrerequisiteStatus Cursor;
	Cursor.Id = TEXT("cursor");
	Cursor.DisplayName = TEXT("Cursor");
	Cursor.Detail = TEXT("External editor launcher");
	Cursor.bRequired = false;
	Cursor.bAvailable = IsExecutableOnPath(TEXT("cursor"));
	Cursor.bEnabled = Cursor.bAvailable;
	Cursor.bCanEnable = false;
	Cursor.ActionHint = Cursor.bAvailable ? TEXT("Available on PATH") : TEXT("Cursor launcher was not found in Unreal's PATH or common user install folders. Install Cursor, then restart Unreal if it still shows Missing.");
	Cursor.InstallCommand = TEXT("winget install -e --id Anysphere.Cursor");
	Cursor.DocumentationUrl = TEXT("https://cursor.com/docs/mcp");
	Result.Add(Cursor);

	FHyperAIStudioPrerequisiteStatus VSCode;
	VSCode.Id = TEXT("vscode");
	VSCode.DisplayName = TEXT("VS Code / Copilot");
	VSCode.Detail = TEXT("External editor launcher");
	VSCode.bRequired = false;
	VSCode.bAvailable = IsExecutableOnPath(TEXT("code"));
	VSCode.bEnabled = VSCode.bAvailable;
	VSCode.bCanEnable = false;
	VSCode.ActionHint = VSCode.bAvailable ? TEXT("Available on PATH") : TEXT("VS Code launcher was not found in Unreal's PATH or common user install folders. Install VS Code, then restart Unreal if it still shows Missing.");
	VSCode.InstallCommand = TEXT("winget install -e --id Microsoft.VisualStudioCode");
	VSCode.DocumentationUrl = TEXT("https://code.visualstudio.com/docs/agent-customization/mcp-servers");
	Result.Add(VSCode);

	FHyperAIStudioPrerequisiteStatus Git;
	Git.Id = TEXT("git");
	Git.DisplayName = TEXT("Git");
	Git.Detail = TEXT("Source control CLI and recommended Claude Code shell support on Windows");
	Git.bRequired = false;
	Git.bAvailable = IsExecutableOnPath(TEXT("git"));
	Git.bEnabled = Git.bAvailable;
	Git.bCanEnable = false;
	Git.ActionHint = Git.bAvailable ? TEXT("Available on PATH") : TEXT("Install Git for normal source control workflows and optional Claude Code Git Bash support.");
	Git.InstallCommand = TEXT("winget install -e --id Git.Git");
	Git.DocumentationUrl = TEXT("https://git-scm.com/download/win");
	Result.Add(Git);

	FHyperAIStudioPrerequisiteStatus Node;
	Node.Id = TEXT("node");
	Node.DisplayName = TEXT("Node.js");
	Node.Detail = TEXT("Often required by community MCP servers");
	Node.bRequired = false;
	Node.bAvailable = IsExecutableOnPath(TEXT("node"));
	Node.bEnabled = Node.bAvailable;
	Node.bCanEnable = false;
	Node.ActionHint = Node.bAvailable ? TEXT("Available on PATH") : TEXT("Install Node.js 20+ LTS for Gemini CLI and npm/npx command-based MCP servers.");
	Node.InstallCommand = TEXT("winget install -e --id OpenJS.NodeJS.LTS");
	Node.DocumentationUrl = TEXT("https://nodejs.org/en/download");
	Result.Add(Node);

	FHyperAIStudioPrerequisiteStatus Npm;
	Npm.Id = TEXT("npm");
	Npm.DisplayName = TEXT("npm");
	Npm.Detail = TEXT("Used by many MCP server packages");
	Npm.bRequired = false;
	Npm.bAvailable = IsExecutableOnPath(TEXT("npm"));
	Npm.bEnabled = Npm.bAvailable;
	Npm.bCanEnable = false;
	Npm.ActionHint = Npm.bAvailable ? TEXT("Available on PATH") : TEXT("Install Node.js LTS; npm is included with the normal Node.js install.");
	Npm.InstallCommand = Node.InstallCommand;
	Npm.DocumentationUrl = Node.DocumentationUrl;
	Result.Add(Npm);

	FHyperAIStudioPrerequisiteStatus Npx;
	Npx.Id = TEXT("npx");
	Npx.DisplayName = TEXT("npx");
	Npx.Detail = TEXT("Common launcher for stdio MCP servers");
	Npx.bRequired = false;
	Npx.bAvailable = IsExecutableOnPath(TEXT("npx"));
	Npx.bEnabled = Npx.bAvailable;
	Npx.bCanEnable = false;
	Npx.ActionHint = Npx.bAvailable ? TEXT("Available on PATH") : TEXT("Install Node.js LTS; npx is included with the normal Node.js/npm install.");
	Npx.InstallCommand = Node.InstallCommand;
	Npx.DocumentationUrl = Node.DocumentationUrl;
	Result.Add(Npx);

	FHyperAIStudioPrerequisiteStatus Uv;
	Uv.Id = TEXT("uv");
	Uv.DisplayName = TEXT("uv");
	Uv.Detail = TEXT("Optional launcher for Python-based MCP servers");
	Uv.bRequired = false;
	Uv.bAvailable = IsExecutableOnPath(TEXT("uv"));
	Uv.bEnabled = Uv.bAvailable;
	Uv.bCanEnable = false;
	Uv.ActionHint = Uv.bAvailable ? TEXT("Available on PATH") : TEXT("Optional. Install uv when a community MCP profile asks for uv or uvx.");
	Uv.InstallCommand = TEXT("powershell -ExecutionPolicy Bypass -Command \"irm https://astral.sh/uv/install.ps1 | iex\"");
	Uv.DocumentationUrl = TEXT("https://docs.astral.sh/uv/getting-started/installation/");
	Result.Add(Uv);

	return Result;
}

TArray<FHyperAIStudioTestCommand> FHyperAIStudioService::GetTestCommands() const
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	const FString AgentName = HyperAIStudio::Private::NormalizeAgentName(FString(), Settings);
	const uint32 Port = Settings ? Settings->UnrealMCPPort : UE::ModelContextProtocol::DefaultServerPort;
	const FString UrlPath = Settings ? HyperAIStudio::Private::CleanUrlPath(Settings->UnrealMCPUrlPath) : FString(UE::ModelContextProtocol::DefaultServerUrlPath);
	const FString WaitScript = FPaths::Combine(GetProjectRoot(), TEXT(".hyperai"), TEXT("Wait-HyperAIStudioMCP.ps1"));

	TArray<FHyperAIStudioTestCommand> Commands;
	Commands.Add({
		TEXT("terminal-connection"),
		TEXT("Test connection in terminal"),
		TEXT("Runs the project-local MCP readiness probe and writes .hyperai/hyperai-status.json."),
		TEXT("Run the terminal readiness test, then report whether Unreal MCP is reachable."),
		AgentName,
		FString::Printf(TEXT("powershell -ExecutionPolicy Bypass -File %s -Port %u -UrlPath %s -TimeoutSeconds 90"),
			*HyperAIStudio::Private::QuotePowerShellSingle(WaitScript),
			Port,
			*HyperAIStudio::Private::QuotePowerShellSingle(UrlPath))
	});
		Commands.Add({
			TEXT("agent-connection"),
			TEXT("Test in agent app"),
			TEXT("Asks the external agent to confirm unreal-mcp connectivity without editing the project."),
				TEXT("Use native `unreal-mcp` only. Say connected and ready, then wait."),
			AgentName,
			FString()
		});
	Commands.Add({
			TEXT("current-level-actors"),
			TEXT("Current level and actors"),
			TEXT("Asks the agent to inspect the open level and selected actors through Unreal MCP."),
				TEXT("Use native MCP only. Call `editor_toolset.toolsets.scene.SceneTools.get_current_level`, then `editor_toolset.toolsets.scene.SceneTools.find_actors` with `{ \"name\": \"\", \"tag\": \"\", \"collision_channels\": [] }`. Return the level and actor names."),
			AgentName,
			FString()
		});
	Commands.Add({
		TEXT("agent-instructions"),
		TEXT("Inspect agent instructions"),
		TEXT("Checks that generated instructions exist and are clear."),
		TEXT("Check the generated instruction file for your agent and mention any missing setup files."),
		AgentName,
		FString()
	});
	Commands.Add({
		TEXT("permission-settings"),
		TEXT("Instruction file check"),
		TEXT("Checks that generated agent rules point at native Unreal MCP."),
		TEXT("Check the generated instruction file for your agent and tell me whether it names native `unreal-mcp` and the direct level/actor fast paths."),
		AgentName,
		FString()
	});
	Commands.Add({
		TEXT("reconnect-drill"),
		TEXT("Reconnect after crash"),
		TEXT("Exercises the start/wait/reconnect instructions without assuming a persistent session."),
		TEXT("Explain the exact steps you would take if Unreal Editor crashed, including which .hyperai scripts to run and how you reconnect to unreal-mcp."),
		AgentName,
		FString()
	});

	return Commands;
}

FHyperAIStudioStatus FHyperAIStudioService::GetStatusSync() const
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	const UModelContextProtocolSettings* MCPSettings = GetDefault<UModelContextProtocolSettings>();

	FHyperAIStudioStatus Status;
	Status.ConfiguredPort = Settings ? Settings->UnrealMCPPort : UE::ModelContextProtocol::DefaultServerPort;
	Status.UrlPath = Settings ? HyperAIStudio::Private::CleanUrlPath(Settings->UnrealMCPUrlPath) : FString(UE::ModelContextProtocol::DefaultServerUrlPath);
	Status.Endpoint = GetEndpoint(Status.ConfiguredPort, Status.UrlPath);

	IModelContextProtocolModule* Module = FModuleManager::Get().LoadModulePtr<IModelContextProtocolModule>(TEXT("ModelContextProtocol"));
	Status.bUnrealMCPModuleAvailable = Module != nullptr;

	if (MCPSettings && Settings)
	{
		Status.bUnrealMCPSettingsConfigured =
			MCPSettings->ServerPortNumber == Settings->UnrealMCPPort
			&& MCPSettings->ServerUrlPath == Status.UrlPath
			&& MCPSettings->bAutoStartServer == Settings->bAutoStartUnrealMCP
			&& MCPSettings->bEnableToolSearch == Settings->bEnableToolSearch;
	}

	if (Module)
	{
		Status.RegisteredToolCount = Module->GetTools().Num();
		if (FModelContextProtocolServer* Server = Module->GetServer())
		{
			Status.bServerRunning = Server->IsServerRunning();
			Status.ActivePort = Server->GetServerPort();
		}
	}

	Status.bRequiredPluginsReady = true;
	TArray<FString> MissingRequiredPlugins;
	for (const FString& PluginName : GetRequiredPluginNames())
	{
		const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(PluginName);
		if (!Plugin.IsValid() || !Plugin->IsEnabled())
		{
			Status.bRequiredPluginsReady = false;
			MissingRequiredPlugins.Add(PluginName);
		}
	}

	Status.bPortListening = IsPortListening(Status.ConfiguredPort);
	Status.bAgentFilesReady = AreAgentFilesReady(GetProjectRoot(), Settings);
	Status.ConfiguredAgentCount = CountConfiguredAgents(GetProjectRoot(), Settings);

	if (!Status.bUnrealMCPModuleAvailable)
	{
		Status.Warnings.Add(TEXT("Epic ModelContextProtocol module is not loaded."));
	}
	if (!Status.bRequiredPluginsReady)
	{
		Status.Warnings.Add(FString::Printf(TEXT("Required Unreal plugins need enable/restart before editor tools are exposed: %s."), *HyperAIStudio::Private::JoinReadable(MissingRequiredPlugins, TEXT("none"))));
	}
	if (Status.bServerRunning && Status.ActivePort != Status.ConfiguredPort)
	{
		Status.Warnings.Add(FString::Printf(TEXT("Unreal MCP is running on port %u, but HyperAIStudio is configured for %u."), Status.ActivePort, Status.ConfiguredPort));
	}
	if (Status.bServerRunning && !Status.bPortListening)
	{
		Status.Warnings.Add(FString::Printf(TEXT("The configured Unreal MCP endpoint is not listening on port %u."), Status.ConfiguredPort));
	}
	if (!Status.bAgentFilesReady)
	{
		Status.Warnings.Add(TEXT("Project agent files are missing or incomplete."));
	}
	if (Status.ConfiguredAgentCount <= 0)
	{
		Status.Warnings.Add(TEXT("No external agent is configured yet."));
	}

	Status.Summary = Status.IsReady() ? TEXT("Ready") : TEXT("Setup needed");
	return Status;
}

void FHyperAIStudioService::RefreshStatusAsync(TFunction<void(const FHyperAIStudioStatus&)> OnComplete) const
{
	FHyperAIStudioStatus Status = GetStatusSync();

	if (!Status.bServerRunning || !Status.bPortListening)
	{
		Status.bHasProbeRun = true;
		Status.bToolsListReachable = false;
		Status.ProbeMessage = Status.bServerRunning
			? FString::Printf(TEXT("Unreal MCP is running, but the configured endpoint is not listening on %s."), *Status.Endpoint)
			: FString::Printf(TEXT("Unreal MCP is not running on %s yet."), *Status.Endpoint);
		OnComplete(Status);
		return;
	}

	Status.bProbeInProgress = true;
	OnComplete(Status);

	const FString Endpoint = Status.Endpoint;
	ProbeToolsListAsync(Endpoint, [this, OnComplete](bool bReachable, const FString& Message, int32 ToolCount)
	{
		FHyperAIStudioStatus UpdatedStatus = GetStatusSync();
		UpdatedStatus.bHasProbeRun = true;
		UpdatedStatus.bProbeInProgress = false;
		UpdatedStatus.bToolsListReachable = bReachable;
		UpdatedStatus.ProbeMessage = Message;
		UpdatedStatus.ProbeToolCount = ToolCount;
		UpdatedStatus.Summary = UpdatedStatus.IsReady() ? TEXT("Ready") : TEXT("Setup needed");
		WriteStatusJson(GetProjectRoot(), UpdatedStatus);
		OnComplete(UpdatedStatus);
	});
}

bool FHyperAIStudioService::SetUpHyperAIStudio(FText& OutMessage)
{
	const bool bNeedsPluginEnable = GetPrerequisites().ContainsByPredicate([](const FHyperAIStudioPrerequisiteStatus& Entry)
	{
		return Entry.bRequired && Entry.bCanEnable;
	});

	FText PluginMessage;
	if (!EnableRequiredPlugins(PluginMessage))
	{
		OutMessage = PluginMessage;
		return false;
	}
	if (bNeedsPluginEnable)
	{
		OutMessage = PluginMessage;
		return true;
	}

	if (!ConfigureUnrealMCPSettings(OutMessage))
	{
		return false;
	}

	FText StartMessage;
	if (!StartUnrealMCP(StartMessage))
	{
		OutMessage = StartMessage;
		return false;
	}

	FText FilesMessage;
	if (!GenerateProjectFiles(FilesMessage))
	{
		OutMessage = FilesMessage;
		return false;
	}

	OutMessage = FText::FromString(TEXT("HyperAIStudio setup finished. Refresh status to validate tools/list and editor toolset readiness."));
	return true;
}

bool FHyperAIStudioService::EnableRequiredPlugins(FText& OutMessage) const
{
	bool bChanged = false;

	for (const FString& PluginName : GetRequiredPluginNames())
	{
		const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(PluginName);
		if (!Plugin.IsValid())
		{
			OutMessage = FText::FromString(FString::Printf(TEXT("Required Unreal plugin `%s` was not found in this engine install."), *PluginName));
			return false;
		}

		if (!Plugin->IsEnabled())
		{
			FText FailReason;
			if (!IProjectManager::Get().SetPluginEnabled(PluginName, true, FailReason))
			{
				OutMessage = FText::Format(NSLOCTEXT("HyperAIStudio", "EnablePluginFailed", "Could not enable {0}: {1}"), FText::FromString(PluginName), FailReason);
				return false;
			}
			bChanged = true;
		}
	}

	if (bChanged)
	{
		FText FailReason;
		if (!IProjectManager::Get().SaveCurrentProjectToDisk(FailReason))
		{
			OutMessage = FText::Format(NSLOCTEXT("HyperAIStudio", "SaveProjectFailed", "Required plugins were enabled, but the project file could not be saved: {0}"), FailReason);
			return false;
		}

		OutMessage = FText::FromString(TEXT("Required Unreal plugins enabled. Restart the editor, then run setup again."));
		return true;
	}

	OutMessage = FText::FromString(TEXT("Required Unreal plugins are already enabled."));
	return true;
}

bool FHyperAIStudioService::StartUnrealMCP(FText& OutMessage) const
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	const uint32 Port = Settings ? Settings->UnrealMCPPort : UE::ModelContextProtocol::DefaultServerPort;
	const FString UrlPath = Settings ? HyperAIStudio::Private::CleanUrlPath(Settings->UnrealMCPUrlPath) : FString(UE::ModelContextProtocol::DefaultServerUrlPath);

	IModelContextProtocolModule* Module = FModuleManager::Get().LoadModulePtr<IModelContextProtocolModule>(TEXT("ModelContextProtocol"));
	if (!Module)
	{
		OutMessage = FText::FromString(TEXT("Could not load Epic ModelContextProtocol module."));
		return false;
	}

	if (FModelContextProtocolServer* Server = Module->GetServer())
	{
		if (Server->IsServerRunning() && Server->GetServerPort() == Port)
		{
			OutMessage = FText::FromString(TEXT("Unreal MCP is already running."));
			return true;
		}

		if (Server->IsServerRunning())
		{
			Module->StopServer();
		}
	}

	Module->StartServer(Port, UrlPath);
	OutMessage = FText::FromString(FString::Printf(TEXT("Unreal MCP start requested on %s."), *GetEndpoint(Port, UrlPath)));
	return true;
}

bool FHyperAIStudioService::StopUnrealMCP(FText& OutMessage) const
{
	IModelContextProtocolModule* Module = FModuleManager::Get().LoadModulePtr<IModelContextProtocolModule>(TEXT("ModelContextProtocol"));
	if (!Module)
	{
		OutMessage = FText::FromString(TEXT("Could not load Epic ModelContextProtocol module."));
		return false;
	}

	Module->StopServer();
	OutMessage = FText::FromString(TEXT("Unreal MCP stopped."));
	return true;
}

bool FHyperAIStudioService::RestartUnrealMCP(FText& OutMessage) const
{
	FText Ignored;
	StopUnrealMCP(Ignored);
	return StartUnrealMCP(OutMessage);
}

bool FHyperAIStudioService::GenerateProjectFiles(FText& OutMessage) const
{
	UHyperAIStudioSettings* MutableSettings = GetMutableDefault<UHyperAIStudioSettings>();
	if (MutableSettings && MutableSettings->EnsureEnabledBuiltInAgentConfigsSelected())
	{
		MutableSettings->SaveConfig();
	}

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}

	const FString ProjectRoot = GetProjectRoot();
	const FString Endpoint = GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath);

	FText StepMessage;
	if (!GenerateAgentInstructions(ProjectRoot, Endpoint, Settings, StepMessage))
	{
		OutMessage = StepMessage;
		return false;
	}
	if (!GenerateClientConfigs(ProjectRoot, Endpoint, Settings, StepMessage))
	{
		OutMessage = StepMessage;
		return false;
	}
	const FString ConfigMessage = StepMessage.ToString();
	if (!GenerateHelperScripts(ProjectRoot, Endpoint, Settings, StepMessage))
	{
		OutMessage = StepMessage;
		return false;
	}

	FHyperAIStudioStatus Status = GetStatusSync();
	WriteStatusJson(ProjectRoot, Status);

	OutMessage = ConfigMessage.Contains(TEXT("Backed up"))
		? FText::FromString(FString::Printf(TEXT("Agent files and helper scripts generated. %s"), *ConfigMessage))
		: FText::FromString(TEXT("Agent files and helper scripts generated."));
	return true;
}

bool FHyperAIStudioService::CreateQuickConnectPromptPackage(const FString& AgentName, FHyperAIStudioPromptPackage& OutPackage, FText& OutMessage) const
{
	OutPackage = FHyperAIStudioPromptPackage();

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}

	const FString ProjectRoot = GetProjectRoot();
	const FString Endpoint = GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath);
	const FString ResolvedAgentName = HyperAIStudio::Private::NormalizeAgentName(AgentName, Settings);

	if (!AreAgentFilesReady(ProjectRoot, Settings))
	{
		FText FilesMessage;
		if (!GenerateProjectFiles(FilesMessage))
		{
			OutMessage = FText::Format(NSLOCTEXT("HyperAIStudio", "QuickPromptFilesGenerationFailed", "Agent files were missing and could not be generated: {0}"), FilesMessage);
			return false;
		}
	}

	if (!HyperAIStudio::Private::WriteQuickPromptPackageFiles(
		ProjectRoot,
		ResolvedAgentName,
		HyperAIStudio::Private::BuildQuickConnectPrompt(ProjectRoot, Endpoint, ResolvedAgentName),
		OutPackage,
		OutMessage))
	{
		return false;
	}

	if (Settings->bAllowClipboardPromptCopy)
	{
		CopyTextToClipboard(OutPackage.PromptText);
	}

	return true;
}

bool FHyperAIStudioService::CreatePromptPackage(const FString& UserIntent, const FString& AgentName, FHyperAIStudioPromptPackage& OutPackage, FText& OutMessage) const
{
	OutPackage = FHyperAIStudioPromptPackage();

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}

	const FString ProjectRoot = GetProjectRoot();
	const FString Endpoint = GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath);
	const FString ResolvedAgentName = HyperAIStudio::Private::NormalizeAgentName(AgentName, Settings);
	const FString Intent = UserIntent.IsEmpty()
		? FString::Printf(TEXT("Say you are connected to %s and ready, then wait for my task."), *HyperAIStudio::Private::GetProjectDisplayName())
		: UserIntent;

	if (!AreAgentFilesReady(ProjectRoot, Settings))
	{
		FText FilesMessage;
		if (!GenerateProjectFiles(FilesMessage))
		{
			OutMessage = FText::Format(NSLOCTEXT("HyperAIStudio", "PromptFilesGenerationFailed", "Agent files were missing and could not be generated: {0}"), FilesMessage);
			return false;
		}
	}

	const TSharedRef<FJsonObject> Context = HyperAIStudio::Private::CaptureContextObject(ProjectRoot, Endpoint, ResolvedAgentName, Intent, nullptr, nullptr);
	if (!HyperAIStudio::Private::WritePromptPackageFiles(ProjectRoot, Endpoint, ResolvedAgentName, Intent, Context, OutPackage, OutMessage))
	{
		return false;
	}
	if (Settings->bAllowClipboardPromptCopy)
	{
		CopyTextToClipboard(OutPackage.PromptText);
	}

	return true;
}

bool FHyperAIStudioService::CreatePromptPackageForAssets(const FString& UserIntent, const FString& AgentName, const TArray<FAssetData>& SelectedAssets, FHyperAIStudioPromptPackage& OutPackage, FText& OutMessage) const
{
	OutPackage = FHyperAIStudioPromptPackage();

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}
	if (SelectedAssets.IsEmpty())
	{
		OutMessage = FText::FromString(TEXT("No Content Browser assets were selected."));
		return false;
	}

	const FString ProjectRoot = GetProjectRoot();
	const FString Endpoint = GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath);
	const FString ResolvedAgentName = HyperAIStudio::Private::NormalizeAgentName(AgentName, Settings);
	const FString Intent = UserIntent.IsEmpty()
		? FString(TEXT("Use the selected Content Browser assets as context. Identify what they are, how they are referenced, and one safe improvement path before making changes."))
		: UserIntent;

	if (!AreAgentFilesReady(ProjectRoot, Settings))
	{
		FText FilesMessage;
		if (!GenerateProjectFiles(FilesMessage))
		{
			OutMessage = FText::Format(NSLOCTEXT("HyperAIStudio", "AssetPromptFilesGenerationFailed", "Agent files were missing and could not be generated: {0}"), FilesMessage);
			return false;
		}
	}

	const TSharedRef<FJsonObject> Context = HyperAIStudio::Private::CaptureContextObject(ProjectRoot, Endpoint, ResolvedAgentName, Intent, nullptr, nullptr, &SelectedAssets);
	if (!HyperAIStudio::Private::WritePromptPackageFiles(ProjectRoot, Endpoint, ResolvedAgentName, Intent, Context, OutPackage, OutMessage))
	{
		return false;
	}

	if (Settings->bAllowClipboardPromptCopy)
	{
		CopyTextToClipboard(OutPackage.PromptText);
	}

	return true;
}

bool FHyperAIStudioService::CreateBlueprintPromptPackage(const FString& UserIntent, const FString& AgentName, const UEdGraph* Graph, const UEdGraphNode* ContextNode, FHyperAIStudioPromptPackage& OutPackage, FText& OutMessage) const
{
	OutPackage = FHyperAIStudioPromptPackage();

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}

	const UEdGraph* ContextGraph = Graph ? Graph : (ContextNode ? ContextNode->GetGraph() : nullptr);
	if (!ContextGraph && !ContextNode)
	{
		OutMessage = FText::FromString(TEXT("No Blueprint graph context was available."));
		return false;
	}

	const FString ProjectRoot = GetProjectRoot();
	const FString Endpoint = GetEndpoint(Settings->UnrealMCPPort, Settings->UnrealMCPUrlPath);
	const FString ResolvedAgentName = HyperAIStudio::Private::NormalizeAgentName(AgentName, Settings);
	const FString Intent = UserIntent.IsEmpty()
		? FString(TEXT("Use the selected Blueprint nodes as context. Explain what they do and wait for the user's next concrete instruction."))
		: UserIntent;

	if (!AreAgentFilesReady(ProjectRoot, Settings))
	{
		FText FilesMessage;
		if (!GenerateProjectFiles(FilesMessage))
		{
			OutMessage = FText::Format(NSLOCTEXT("HyperAIStudio", "BlueprintPromptFilesGenerationFailed", "Agent files were missing and could not be generated: {0}"), FilesMessage);
			return false;
		}
	}

	const TSharedRef<FJsonObject> Context = HyperAIStudio::Private::CaptureContextObject(ProjectRoot, Endpoint, ResolvedAgentName, Intent, ContextGraph, ContextNode);
	if (!HyperAIStudio::Private::WritePromptPackageFiles(ProjectRoot, Endpoint, ResolvedAgentName, Intent, Context, OutPackage, OutMessage))
	{
		return false;
	}

	if (Settings->bAllowClipboardPromptCopy)
	{
		CopyTextToClipboard(OutPackage.PromptText);
	}

	return true;
}

bool FHyperAIStudioService::CreateTestPromptPackage(const FString& TestId, const FString& AgentName, FHyperAIStudioPromptPackage& OutPackage, FText& OutMessage) const
{
	if (TestId == TEXT("agent-connection"))
	{
		return CreateQuickConnectPromptPackage(AgentName, OutPackage, OutMessage);
	}

	for (const FHyperAIStudioTestCommand& Command : GetTestCommands())
	{
		if (Command.Id == TestId)
		{
			const FString ResolvedAgentName = AgentName.IsEmpty() ? Command.AgentName : AgentName;
			if (!CreatePromptPackage(Command.Intent, ResolvedAgentName, OutPackage, OutMessage))
			{
				return false;
			}

			if (!Command.TerminalCommand.IsEmpty())
			{
				OutPackage.TerminalCommand = Command.TerminalCommand;
			}
			OutPackage.Message = FString::Printf(TEXT("%s is ready."), *Command.Title);
			OutMessage = FText::FromString(OutPackage.Message);
			return true;
		}
	}

	OutMessage = FText::FromString(FString::Printf(TEXT("Unknown HyperAIStudio test command `%s`."), *TestId));
	return false;
}

bool FHyperAIStudioService::AutoCommentBlueprintNodes(const UEdGraph* Graph, const UEdGraphNode* ContextNode, FText& OutMessage) const
{
	const UEdGraph* ContextGraph = Graph ? Graph : (ContextNode ? ContextNode->GetGraph() : nullptr);
	UEdGraph* MutableGraph = const_cast<UEdGraph*>(ContextGraph);
	if (!MutableGraph)
	{
		OutMessage = FText::FromString(TEXT("No Blueprint graph context was available."));
		return false;
	}

	TArray<const UEdGraphNode*> Nodes = HyperAIStudio::Private::CollectBlueprintContextNodes(ContextGraph, ContextNode);
	Nodes.RemoveAll([](const UEdGraphNode* Node)
	{
		return !Node || Node->IsA<UEdGraphNode_Comment>();
	});

	if (Nodes.Num() == 0)
	{
		OutMessage = FText::FromString(TEXT("Select one or more Blueprint nodes before auto-commenting."));
		return false;
	}

	int32 MinX = TNumericLimits<int32>::Max();
	int32 MinY = TNumericLimits<int32>::Max();
	int32 MaxX = TNumericLimits<int32>::Min();
	int32 MaxY = TNumericLimits<int32>::Min();
	for (const UEdGraphNode* Node : Nodes)
	{
		MinX = FMath::Min(MinX, Node->NodePosX);
		MinY = FMath::Min(MinY, Node->NodePosY);
		MaxX = FMath::Max(MaxX, Node->NodePosX + HyperAIStudio::Private::EstimateNodeWidth(Node));
		MaxY = FMath::Max(MaxY, Node->NodePosY + HyperAIStudio::Private::EstimateNodeHeight(Node));
	}

	constexpr int32 Padding = 72;
	const int32 CommentX = MinX - Padding;
	const int32 CommentY = MinY - Padding;
	const int32 CommentWidth = FMath::Max(360, (MaxX - MinX) + Padding * 2);
	const int32 CommentHeight = FMath::Max(220, (MaxY - MinY) + Padding * 2);

	FScopedTransaction Transaction(NSLOCTEXT("HyperAIStudio", "AutoCommentBlueprintNodesTransaction", "HyperAIStudio Auto Comment Blueprint Nodes"));
	if (UBlueprint* Blueprint = FBlueprintEditorUtils::FindBlueprintForGraph(ContextGraph))
	{
		Blueprint->Modify();
	}
	MutableGraph->Modify();

	UEdGraphNode_Comment* CommentNode = NewObject<UEdGraphNode_Comment>(MutableGraph);
	CommentNode->SetFlags(RF_Transactional);
	CommentNode->CreateNewGuid();
	CommentNode->PostPlacedNewNode();
	CommentNode->NodePosX = CommentX;
	CommentNode->NodePosY = CommentY;
	CommentNode->NodeWidth = CommentWidth;
	CommentNode->NodeHeight = CommentHeight;
	CommentNode->NodeComment = HyperAIStudio::Private::BuildAutoCommentText(Nodes);
	CommentNode->FontSize = 18;
	CommentNode->CommentColor = FLinearColor(0.08f, 0.18f, 0.24f, 0.85f);
	CommentNode->MoveMode = ECommentBoxMode::GroupMovement;

	MutableGraph->AddNode(CommentNode, true, false);
	if (UBlueprint* Blueprint = FBlueprintEditorUtils::FindBlueprintForGraph(ContextGraph))
	{
		FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
	}
	MutableGraph->NotifyGraphChanged();

	OutMessage = FText::FromString(FString::Printf(TEXT("Added a comment around %d selected Blueprint node(s)."), Nodes.Num()));
	return true;
}

bool FHyperAIStudioService::AddDefaultCustomServer(FText& OutMessage) const
{
	UHyperAIStudioSettings* Settings = GetMutableDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}

	const int32 NextIndex = Settings->ExtraServers.Num() + 1;
	FHyperAIStudioMCPServerEntry Entry;
	Entry.Id = FString::Printf(TEXT("custom-mcp-%d"), NextIndex);
	Entry.DisplayName = FString::Printf(TEXT("Custom MCP Server %d"), NextIndex);
	Entry.Description = TEXT("Project-local custom MCP server.");
	Entry.Url = TEXT("http://127.0.0.1:9000/mcp");
	Entry.Priority = 100 + NextIndex;
	Entry.bEnabled = false;
	Settings->ExtraServers.Add(Entry);
	Settings->SaveConfig();

	OutMessage = FText::FromString(TEXT("Added a disabled custom MCP server entry. Edit it in Editor Preferences > HyperAIStudio."));
	return true;
}

bool FHyperAIStudioService::ImportMCPProfileFromClipboard(FText& OutMessage) const
{
	FString ClipboardText;
	FPlatformApplicationMisc::ClipboardPaste(ClipboardText);
	if (ClipboardText.TrimStartAndEnd().IsEmpty())
	{
		OutMessage = FText::FromString(TEXT("Clipboard is empty. Copy a hyperai-mcp.json profile first."));
		return false;
	}

	return ImportMCPProfileFromJson(ClipboardText, OutMessage);
}

bool FHyperAIStudioService::ImportExampleMCPProfile(FText& OutMessage) const
{
	return ImportMCPProfileFromJson(GetExampleMCPProfileJson(), OutMessage);
}

bool FHyperAIStudioService::ImportHyperUEMCPProfile(FText& OutMessage) const
{
	if (!ImportMCPProfileFromJson(GetHyperUEMCPProfileJson(), OutMessage))
	{
		return false;
	}

	UHyperAIStudioSettings* Settings = GetMutableDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		return true;
	}

	const int32 EntryIndex = Settings->ExtraServers.IndexOfByPredicate([](const FHyperAIStudioMCPServerEntry& Entry)
	{
		return Entry.Id == TEXT("hyper-ue-mcp");
	});
	if (Settings->ExtraServers.IsValidIndex(EntryIndex))
	{
		Settings->ExtraServers[EntryIndex].bEnabled = true;
		Settings->SaveConfig();
		OutMessage = FText::FromString(TEXT("Installed Hyper UE MCP full runtime profile and enabled it for generated agent configs."));
	}
	return true;
}

bool FHyperAIStudioService::DisableHyperUEMCPProfile(FText& OutMessage) const
{
	UHyperAIStudioSettings* Settings = GetMutableDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}

	const int32 EntryIndex = Settings->ExtraServers.IndexOfByPredicate([](const FHyperAIStudioMCPServerEntry& Entry)
	{
		return Entry.Id == TEXT("hyper-ue-mcp");
	});
	if (!Settings->ExtraServers.IsValidIndex(EntryIndex))
	{
		OutMessage = FText::FromString(TEXT("Hyper UE MCP is not installed yet."));
		return false;
	}

	Settings->ExtraServers[EntryIndex].bEnabled = false;
	Settings->SaveConfig();
	OutMessage = FText::FromString(TEXT("Stopped/disabled Hyper UE MCP for generated configs. Close any external-agent-owned stdio session to stop a client-owned process."));
	return true;
}

bool FHyperAIStudioService::ImportHyperKnowledgeMCPProfile(FText& OutMessage) const
{
	if (!ImportMCPProfileFromJson(GetHyperKnowledgeMCPProfileJson(), OutMessage))
	{
		return false;
	}

	UHyperAIStudioSettings* Settings = GetMutableDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		return true;
	}

	const int32 EntryIndex = Settings->ExtraServers.IndexOfByPredicate([](const FHyperAIStudioMCPServerEntry& Entry)
	{
		return Entry.Id == TEXT("hyper-knowledge-mcp");
	});
	if (Settings->ExtraServers.IsValidIndex(EntryIndex))
	{
		Settings->ExtraServers[EntryIndex].bEnabled = true;
		Settings->SaveConfig();
		OutMessage = FText::FromString(TEXT("Installed Hyper Knowledge MCP profile and enabled it for generated agent configs."));
	}
	return true;
}

bool FHyperAIStudioService::ImportMCPProfileFromJson(const FString& JsonText, FText& OutMessage) const
{
	TSharedPtr<FJsonObject> RootObject;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, RootObject) || !RootObject.IsValid())
	{
		OutMessage = FText::FromString(TEXT("Clipboard did not contain valid JSON."));
		return false;
	}

	FString Schema;
	RootObject->TryGetStringField(TEXT("schema"), Schema);
	if (!Schema.IsEmpty() && Schema != TEXT("hyperai.mcp.v1"))
	{
		OutMessage = FText::FromString(FString::Printf(TEXT("Unsupported MCP profile schema `%s`."), *Schema));
		return false;
	}

	FString Id;
	FString Name;
	FString Description;
	FString Transport;
	FString Url;
	FString Command;
	FString InstallCommand;
	FString DocumentationUrl;
	FString ProfileSetupNotes;
	int32 Priority = 100;
	RootObject->TryGetStringField(TEXT("id"), Id);
	RootObject->TryGetStringField(TEXT("name"), Name);
	RootObject->TryGetStringField(TEXT("displayName"), Name);
	RootObject->TryGetStringField(TEXT("description"), Description);
	RootObject->TryGetStringField(TEXT("transport"), Transport);
	RootObject->TryGetStringField(TEXT("url"), Url);
	RootObject->TryGetStringField(TEXT("command"), Command);
	RootObject->TryGetStringField(TEXT("installCommand"), InstallCommand);
	RootObject->TryGetStringField(TEXT("documentationUrl"), DocumentationUrl);
	RootObject->TryGetStringField(TEXT("docsUrl"), DocumentationUrl);
	RootObject->TryGetStringField(TEXT("setupNotes"), ProfileSetupNotes);
	RootObject->TryGetNumberField(TEXT("priority"), Priority);

	const TArray<FString> Args = HyperAIStudio::Private::ReadStringArrayField(RootObject.ToSharedRef(), TEXT("args"));
	const TArray<FString> Domains = HyperAIStudio::Private::ReadStringArrayField(RootObject.ToSharedRef(), TEXT("domains"));
	const TArray<FString> TargetClients = HyperAIStudio::Private::ReadStringArrayField(RootObject.ToSharedRef(), TEXT("targetClients"));
	const TArray<FString> AgentInstructions = HyperAIStudio::Private::ReadStringArrayField(RootObject.ToSharedRef(), TEXT("agentInstructions"));

	const FString NormalizedTransport = Transport.ToLower();
	const bool bCommandTransport = NormalizedTransport == TEXT("stdio") || NormalizedTransport == TEXT("command");
	const bool bHttpTransport = NormalizedTransport.IsEmpty()
		|| NormalizedTransport == TEXT("http")
		|| NormalizedTransport == TEXT("streamable-http")
		|| NormalizedTransport == TEXT("streamable_http")
		|| NormalizedTransport == TEXT("url");

	if (!bCommandTransport && !bHttpTransport)
	{
		OutMessage = FText::FromString(FString::Printf(TEXT("Unsupported MCP profile transport `%s`."), *Transport));
		return false;
	}

	if (Name.IsEmpty())
	{
		Name = Id.IsEmpty() ? TEXT("Imported MCP Server") : Id;
	}
	if (Id.IsEmpty())
	{
		Id = Name;
	}

	if (bCommandTransport && Command.IsEmpty())
	{
		OutMessage = FText::FromString(TEXT("Command/stdio MCP profile did not include a command."));
		return false;
	}
	if (bHttpTransport && Url.IsEmpty())
	{
		OutMessage = FText::FromString(TEXT("HTTP MCP profile did not include a url."));
		return false;
	}

	FString SetupNotes;
	const TArray<TSharedPtr<FJsonValue>>* EnvValues = nullptr;
	if (RootObject->TryGetArrayField(TEXT("env"), EnvValues) && EnvValues)
	{
		TArray<FString> EnvNames;
		for (const TSharedPtr<FJsonValue>& EnvValue : *EnvValues)
		{
			const TSharedPtr<FJsonObject> EnvObject = EnvValue.IsValid() ? EnvValue->AsObject() : nullptr;
			if (!EnvObject.IsValid())
			{
				continue;
			}

			FString EnvName;
			if (EnvObject->TryGetStringField(TEXT("name"), EnvName) && !EnvName.IsEmpty())
			{
				EnvNames.Add(EnvName);
			}
		}
		if (EnvNames.Num() > 0)
		{
			SetupNotes = FString::Printf(TEXT("Profile declares environment variables: %s. HyperAIStudio did not import secret values."), *HyperAIStudio::Private::JoinReadable(EnvNames, TEXT("none")));
		}
	}
	if (!InstallCommand.IsEmpty())
	{
		SetupNotes += FString::Printf(TEXT("%sInstall command: %s."), SetupNotes.IsEmpty() ? TEXT("") : TEXT(" "), *InstallCommand);
	}
	if (!DocumentationUrl.IsEmpty())
	{
		SetupNotes += FString::Printf(TEXT("%sDocs: %s."), SetupNotes.IsEmpty() ? TEXT("") : TEXT(" "), *DocumentationUrl);
	}
	if (!ProfileSetupNotes.IsEmpty())
	{
		SetupNotes += FString::Printf(TEXT("%s%s"), SetupNotes.IsEmpty() ? TEXT("") : TEXT(" "), *ProfileSetupNotes);
	}

	UHyperAIStudioSettings* Settings = GetMutableDefault<UHyperAIStudioSettings>();
	if (!Settings)
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio settings are unavailable."));
		return false;
	}

	FHyperAIStudioMCPServerEntry Entry;
	Entry.Id = HyperAIStudio::Private::NormalizeServerId(Id, Name);
	Entry.DisplayName = Name;
	Entry.Description = Description;
	Entry.Transport = bCommandTransport ? EHyperAIStudioMCPTransport::Command : EHyperAIStudioMCPTransport::StreamableHttp;
	Entry.Url = Url;
	Entry.Command = Command;
	Entry.Arguments = Args;
	Entry.Priority = FMath::Clamp(Priority, 0, 10000);
	Entry.Domains = Domains;
	Entry.TargetClients = TargetClients;
	Entry.AgentInstructions = AgentInstructions;
	Entry.SetupNotes = SetupNotes;
	Entry.bEnabled = false;

	const int32 ExistingIndex = Settings->ExtraServers.IndexOfByPredicate([&Entry](const FHyperAIStudioMCPServerEntry& ExistingEntry)
	{
		return HyperAIStudio::Private::NormalizeServerId(ExistingEntry.Id, ExistingEntry.DisplayName) == Entry.Id;
	});
	if (Settings->ExtraServers.IsValidIndex(ExistingIndex))
	{
		Settings->ExtraServers[ExistingIndex] = Entry;
		Settings->SaveConfig();
		OutMessage = FText::FromString(FString::Printf(TEXT("Updated disabled MCP profile `%s`. Review it, then enable it when ready."), *Entry.DisplayName));
		return true;
	}

	Settings->ExtraServers.Add(Entry);
	Settings->SaveConfig();

	OutMessage = FText::FromString(FString::Printf(TEXT("Imported disabled MCP profile `%s`. Review it, then enable it when ready."), *Entry.DisplayName));
	return true;
}

void FHyperAIStudioService::TestExtraMCPServerAsync(int32 ServerIndex, TFunction<void(bool bOk, const FString& Message)> OnComplete) const
{
	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (!Settings || !Settings->ExtraServers.IsValidIndex(ServerIndex))
	{
		OnComplete(false, TEXT("That MCP server entry no longer exists."));
		return;
	}

	const FHyperAIStudioMCPServerEntry Entry = Settings->ExtraServers[ServerIndex];
	if (Entry.Transport == EHyperAIStudioMCPTransport::Command)
	{
		if (Entry.Command.IsEmpty())
		{
			OnComplete(false, FString::Printf(TEXT("%s has no command configured."), *Entry.DisplayName));
			return;
		}

		if (!IsExecutableOnPath(Entry.Command))
		{
			OnComplete(false, FString::Printf(TEXT("%s command `%s` was not found on PATH. Review setup notes/install command before enabling this server."), *Entry.DisplayName, *Entry.Command));
			return;
		}

		OnComplete(true, FString::Printf(TEXT("%s command `%s` is available on PATH. HyperAIStudio does not start stdio MCP servers; the external agent client will launch it from the generated config."), *Entry.DisplayName, *Entry.Command));
		return;
	}

	if (Entry.Url.IsEmpty())
	{
		OnComplete(false, FString::Printf(TEXT("%s has no URL configured."), *Entry.DisplayName));
		return;
	}

	ProbeToolsListAsync(Entry.Url, [Entry, OnComplete](bool bReachable, const FString& Message, int32 ToolCount)
	{
		if (bReachable)
		{
			OnComplete(true, FString::Printf(TEXT("%s tools/list reachable with %d advertised tools."), *Entry.DisplayName, ToolCount));
			return;
		}
		OnComplete(false, FString::Printf(TEXT("%s test failed: %s"), *Entry.DisplayName, *Message));
	});
}

FString FHyperAIStudioService::GetExampleMCPProfileJson() const
{
	return TEXT("{\n")
		TEXT("  \"schema\": \"hyperai.mcp.v1\",\n")
		TEXT("  \"id\": \"project-docs\",\n")
		TEXT("  \"name\": \"Project Docs Filesystem MCP\",\n")
		TEXT("  \"description\": \"Disabled template for exposing a reviewed project docs folder through the official filesystem MCP server.\",\n")
		TEXT("  \"transport\": \"stdio\",\n")
		TEXT("  \"command\": \"npx\",\n")
		TEXT("  \"args\": [\"-y\", \"@modelcontextprotocol/server-filesystem\", \".\"],\n")
		TEXT("  \"url\": \"\",\n")
		TEXT("  \"installCommand\": \"npm view @modelcontextprotocol/server-filesystem version\",\n")
		TEXT("  \"documentationUrl\": \"https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem\",\n")
		TEXT("  \"setupNotes\": \"Disabled template. Before enabling, replace the final args entry with the smallest project docs/design-notes folder the agent should read. Do not expose more of the project than needed.\",\n")
		TEXT("  \"domains\": [\"docs\", \"project\"],\n")
		TEXT("  \"priority\": 60,\n")
		TEXT("  \"targetClients\": [\"codex\", \"claude\", \"cursor\", \"vscode\"],\n")
		TEXT("  \"agentInstructions\": [\n")
		TEXT("    \"Use this server only for reviewed project documentation and design notes.\",\n")
		TEXT("    \"Use unreal-mcp for live Unreal Editor actions.\"\n")
		TEXT("  ]\n")
		TEXT("}\n");
}

FString FHyperAIStudioService::GetHyperUEMCPProfileJson() const
{
	const FString Server = HyperAIStudio::Private::EscapeJsonString(HyperAIStudio::Private::GetPackagedMCPServerPath(TEXT("HyperUEMCPFull"), TEXT("RuntimeSource/hyper_ue_mcp_stdio.py")));
	const FString Manifest = HyperAIStudio::Private::EscapeJsonString(HyperAIStudio::Private::GetPackagedMCPServerPath(TEXT("HyperUEMCPFull"), TEXT("RuntimeSource/tool_manifest.json")));
	const FString Config = HyperAIStudio::Private::EscapeJsonString(HyperAIStudio::Private::GetPackagedMCPServerPath(TEXT("HyperUEMCPFull"), TEXT("RuntimeSource/config.json")));
	const FString DocsPath = HyperAIStudio::Private::EscapeJsonString(HyperAIStudio::Private::GetPackagedMCPServerPath(TEXT("HyperUEMCPFull"), TEXT("README.md")));
	return FString::Printf(TEXT("{\n")
		TEXT("  \"schema\": \"hyperai.mcp.v1\",\n")
		TEXT("  \"id\": \"hyper-ue-mcp\",\n")
		TEXT("  \"name\": \"Hyper UE MCP\",\n")
		TEXT("  \"description\": \"Bundled standalone Hyper UE MCP runtime owned by HyperAIStudio. It does not replace Epic Unreal MCP.\",\n")
		TEXT("  \"transport\": \"stdio\",\n")
		TEXT("  \"command\": \"python\",\n")
		TEXT("  \"args\": [\"%s\", \"--manifest\", \"%s\", \"--config\", \"%s\"],\n")
		TEXT("  \"url\": \"\",\n")
		TEXT("  \"installCommand\": \"python --version\",\n")
		TEXT("  \"documentationUrl\": \"%s\",\n")
		TEXT("  \"setupNotes\": \"Packaged under HyperAIStudio/Resources/MCPServers/HyperUEMCPFull. Exposes 534 Hyper UE tools across 82 modules and launches directly through Python, without packaged PowerShell scripts. Tool calls use the local Hyper UE editor TCP bridge at 127.0.0.1:55557. The optional HTTP fallback bridge is http://127.0.0.1:8765. Priority 95. Use when the task explicitly needs the expanded Hyper UE surface; keep Epic unreal-mcp as the locked primary live editor server. Disable/Stop removes this server from generated configs; external-agent-owned stdio processes must be closed by that agent/client.\",\n")
		TEXT("  \"domains\": [\"unreal\", \"editor\", \"hyper-ue\"],\n")
		TEXT("  \"priority\": 95,\n")
		TEXT("  \"targetClients\": [\"codex\", \"claude\", \"cursor\", \"vscode\", \"gemini\"],\n")
		TEXT("  \"agentInstructions\": [\n")
		TEXT("    \"Use unreal-mcp as the locked primary Epic Unreal MCP server for normal editor actions.\",\n")
		TEXT("    \"Use Hyper UE MCP when the task explicitly needs the expanded packaged 534-tool Hyper UE surface.\",\n")
		TEXT("    \"Hyper UE tool calls target the local editor TCP bridge at 127.0.0.1:55557; the optional HTTP fallback bridge is http://127.0.0.1:8765 and should only be used when explicitly requested.\"\n")
		TEXT("  ]\n")
		TEXT("}\n"), *Server, *Manifest, *Config, *DocsPath);
}

FString FHyperAIStudioService::GetHyperKnowledgeMCPProfileJson() const
{
	const FString Server = HyperAIStudio::Private::EscapeJsonString(HyperAIStudio::Private::GetPackagedMCPServerPath(TEXT("Shared"), TEXT("mcp_stdio_server.py")));
	const FString Manifest = HyperAIStudio::Private::EscapeJsonString(HyperAIStudio::Private::GetPackagedMCPServerPath(TEXT("HyperKnowledgeMCP"), TEXT("manifest.json")));
	const FString DocsPath = HyperAIStudio::Private::EscapeJsonString(HyperAIStudio::Private::GetPackagedMCPServerPath(TEXT("HyperKnowledgeMCP"), TEXT("README.md")));
	return FString::Printf(TEXT("{\n")
		TEXT("  \"schema\": \"hyperai.mcp.v1\",\n")
		TEXT("  \"id\": \"hyper-knowledge-mcp\",\n")
		TEXT("  \"name\": \"Hyper Knowledge MCP\",\n")
		TEXT("  \"description\": \"Optional packaged knowledge/search MCP for HyperAIStudio project docs and curated context.\",\n")
		TEXT("  \"transport\": \"stdio\",\n")
		TEXT("  \"command\": \"python\",\n")
		TEXT("  \"args\": [\"%s\", \"--manifest\", \"%s\"],\n")
		TEXT("  \"url\": \"\",\n")
		TEXT("  \"installCommand\": \"python --version\",\n")
		TEXT("  \"documentationUrl\": \"%s\",\n")
		TEXT("  \"setupNotes\": \"Packaged under HyperAIStudio/Resources/MCPServers/HyperKnowledgeMCP. It launches directly through Python, without packaged PowerShell scripts. It exposes curated docs/context lookup only; do not put secrets in profile files.\",\n")
		TEXT("  \"domains\": [\"docs\", \"knowledge\", \"hyperai\"],\n")
		TEXT("  \"priority\": 70,\n")
		TEXT("  \"targetClients\": [\"codex\", \"claude\", \"cursor\", \"vscode\", \"gemini\"],\n")
		TEXT("  \"agentInstructions\": [\n")
		TEXT("    \"Use Hyper Knowledge MCP for HyperAIStudio project docs and curated local context.\",\n")
		TEXT("    \"Use unreal-mcp for live Unreal Editor actions.\"\n")
		TEXT("  ]\n")
		TEXT("}\n"), *Server, *Manifest, *DocsPath);
}

FString FHyperAIStudioService::GetProviderMCPProfileJson(const FString& ProviderId) const
{
	const FString NormalizedProviderId = HyperAIStudio::Private::NormalizeServerId(ProviderId, ProviderId);

	FString Id;
	FString Name;
	FString Description;
	FString Url;
	FString DocumentationUrl;
	FString EnvName;
	FString EnvDescription;
	FString SetupNotes;
	TArray<FString> Domains;
	int32 Priority = 120;

	if (NormalizedProviderId == TEXT("meshy"))
	{
		Id = TEXT("meshy-provider");
		Name = TEXT("Meshy Provider MCP");
		Description = TEXT("Optional 3D asset generation profile for a local Meshy-compatible MCP server.");
		Url = TEXT("http://127.0.0.1:9101/mcp");
		DocumentationUrl = TEXT("https://docs.meshy.ai/en/api/quick-start");
		EnvName = TEXT("MESHY_API_KEY");
		EnvDescription = TEXT("Meshy API key for your local provider MCP server.");
		SetupNotes = TEXT("Disabled template. Configure and run your chosen local Meshy MCP server, set MESHY_API_KEY outside shareable profile files, update the URL if needed, then enable it.");
		Domains = { TEXT("3d"), TEXT("assets"), TEXT("provider") };
	}
	else if (NormalizedProviderId == TEXT("tripo"))
	{
		Id = TEXT("tripo-provider");
		Name = TEXT("Tripo Provider MCP");
		Description = TEXT("Optional text/image-to-3D profile for a local Tripo-compatible MCP server.");
		Url = TEXT("http://127.0.0.1:9102/mcp");
		DocumentationUrl = TEXT("https://platform.tripo3d.ai/docs/quick-start");
		EnvName = TEXT("TRIPO_API_KEY");
		EnvDescription = TEXT("Tripo API key for your local provider MCP server.");
		SetupNotes = TEXT("Disabled template. Configure and run your chosen local Tripo MCP server, set TRIPO_API_KEY outside shareable profile files, update the URL if needed, then enable it.");
		Domains = { TEXT("3d"), TEXT("assets"), TEXT("provider") };
	}
	else if (NormalizedProviderId == TEXT("elevenlabs"))
	{
		Id = TEXT("elevenlabs-provider");
		Name = TEXT("ElevenLabs Provider MCP");
		Description = TEXT("Optional voice/audio profile for a local ElevenLabs-compatible MCP server.");
		Url = TEXT("http://127.0.0.1:9103/mcp");
		DocumentationUrl = TEXT("https://elevenlabs.io/docs/api-reference/introduction");
		EnvName = TEXT("ELEVENLABS_API_KEY");
		EnvDescription = TEXT("ElevenLabs API key for your local provider MCP server.");
		SetupNotes = TEXT("Disabled template. Configure and run your chosen local ElevenLabs MCP server, set ELEVENLABS_API_KEY outside shareable profile files, update the URL if needed, then enable it.");
		Domains = { TEXT("audio"), TEXT("voice"), TEXT("provider") };
	}
	else if (NormalizedProviderId == TEXT("custom"))
	{
		Id = TEXT("custom-provider");
		Name = TEXT("Custom Provider MCP");
		Description = TEXT("Optional template for a studio-specific local MCP provider.");
		Url = TEXT("http://127.0.0.1:9100/mcp");
		DocumentationUrl = TEXT("https://modelcontextprotocol.io/docs/getting-started/intro");
		EnvName = TEXT("CUSTOM_PROVIDER_API_KEY");
		EnvDescription = TEXT("Optional key for your local provider MCP server.");
		SetupNotes = TEXT("Disabled template. Replace the name, URL, domains, and environment variable with your studio provider server details before enabling it.");
		Domains = { TEXT("provider"), TEXT("custom") };
		Priority = 140;
	}
	else
	{
		return FString();
	}

	TSharedRef<FJsonObject> RootObject = MakeShared<FJsonObject>();
	RootObject->SetStringField(TEXT("schema"), TEXT("hyperai.mcp.v1"));
	RootObject->SetStringField(TEXT("id"), Id);
	RootObject->SetStringField(TEXT("name"), Name);
	RootObject->SetStringField(TEXT("description"), Description);
	RootObject->SetStringField(TEXT("transport"), TEXT("http"));
	RootObject->SetStringField(TEXT("url"), Url);
	RootObject->SetStringField(TEXT("documentationUrl"), DocumentationUrl);
	RootObject->SetStringField(TEXT("setupNotes"), SetupNotes);
	RootObject->SetNumberField(TEXT("priority"), Priority);

	TArray<TSharedPtr<FJsonValue>> DomainValues;
	for (const FString& Domain : Domains)
	{
		DomainValues.Add(MakeShared<FJsonValueString>(Domain));
	}
	RootObject->SetArrayField(TEXT("domains"), DomainValues);

	TArray<TSharedPtr<FJsonValue>> TargetValues;
	const TArray<FString> TargetClients = { TEXT("codex"), TEXT("claude"), TEXT("cursor"), TEXT("vscode"), TEXT("gemini") };
	for (const FString& TargetClient : TargetClients)
	{
		TargetValues.Add(MakeShared<FJsonValueString>(TargetClient));
	}
	RootObject->SetArrayField(TEXT("targetClients"), TargetValues);

	TArray<TSharedPtr<FJsonValue>> EnvValues;
	TSharedRef<FJsonObject> EnvObject = MakeShared<FJsonObject>();
	EnvObject->SetStringField(TEXT("name"), EnvName);
	EnvObject->SetBoolField(TEXT("required"), NormalizedProviderId != TEXT("custom"));
	EnvObject->SetBoolField(TEXT("secret"), true);
	EnvObject->SetStringField(TEXT("description"), EnvDescription);
	EnvValues.Add(MakeShared<FJsonValueObject>(EnvObject));
	RootObject->SetArrayField(TEXT("env"), EnvValues);

	TArray<TSharedPtr<FJsonValue>> InstructionValues;
	InstructionValues.Add(MakeShared<FJsonValueString>(FString::Printf(TEXT("Use %s only after the user explicitly asks for that provider workflow."), *Name)));
	InstructionValues.Add(MakeShared<FJsonValueString>(TEXT("Use unreal-mcp for live Unreal Editor actions, asset imports, and project inspection.")));
	RootObject->SetArrayField(TEXT("agentInstructions"), InstructionValues);

	FString Output;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
	if (!FJsonSerializer::Serialize(RootObject, Writer))
	{
		return FString();
	}
	Output += LINE_TERMINATOR;
	return Output;
}

bool FHyperAIStudioService::OpenAgentsFile(FText& OutMessage) const
{
	const FString Path = FPaths::Combine(GetProjectRoot(), TEXT("AGENTS.md"));
	if (!FPaths::FileExists(Path))
	{
		OutMessage = FText::FromString(TEXT("AGENTS.md does not exist yet. Run Set Up HyperAIStudio first."));
		return false;
	}

	FPlatformProcess::LaunchFileInDefaultExternalApplication(*Path);
	OutMessage = FText::FromString(TEXT("Opened AGENTS.md."));
	return true;
}

bool FHyperAIStudioService::OpenClaudeFile(FText& OutMessage) const
{
	const FString Path = FPaths::Combine(GetProjectRoot(), TEXT("CLAUDE.md"));
	if (!FPaths::FileExists(Path))
	{
		OutMessage = FText::FromString(TEXT("CLAUDE.md does not exist yet. Enable Claude instructions and run Set Up HyperAIStudio."));
		return false;
	}

	FPlatformProcess::LaunchFileInDefaultExternalApplication(*Path);
	OutMessage = FText::FromString(TEXT("Opened CLAUDE.md."));
	return true;
}

bool FHyperAIStudioService::OpenIncludedDocs(FText& OutMessage) const
{
	const FString Url = GetDocumentationUrl();
	if (Url.IsEmpty())
	{
		OutMessage = FText::FromString(TEXT("HyperAIStudio documentation URL is not configured."));
		return false;
	}

	FPlatformProcess::LaunchURL(*Url, nullptr, nullptr);
	OutMessage = FText::FromString(TEXT("Opened HyperAIStudio documentation."));
	return true;
}

bool FHyperAIStudioService::OpenProjectFolder(FText& OutMessage) const
{
	const FString ProjectRoot = GetProjectRoot();
	if (!FPaths::DirectoryExists(ProjectRoot))
	{
		OutMessage = FText::FromString(TEXT("Project folder was not found."));
		return false;
	}

	FPlatformProcess::ExploreFolder(*ProjectRoot);
	OutMessage = FText::FromString(TEXT("Opened project folder."));
	return true;
}

bool FHyperAIStudioService::BuildCodexAppLaunchPlanForPrompt(const FHyperAIStudioPromptPackage& Package, FHyperAIStudioCodexAppLaunchPlan& OutPlan, FText& OutMessage) const
{
	OutPlan = FHyperAIStudioCodexAppLaunchPlan();

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (Settings && !Settings->bAllowTerminalLaunch)
	{
		OutMessage = FText::FromString(TEXT("External agent launch is disabled in HyperAIStudio settings."));
		return false;
	}

	if (Package.PromptPath.IsEmpty() || !FPaths::FileExists(Package.PromptPath))
	{
		OutMessage = FText::FromString(TEXT("Copy or send a prompt before opening Codex."));
		return false;
	}

	FString CodexPath;
	if (!FindExecutableOnPath(TEXT("codex"), CodexPath))
	{
		OutMessage = FText::FromString(TEXT("Codex CLI was not found in PATH or common user install folders. Install Codex or use Copy Prompt."));
		return false;
	}

	const FString ProjectRoot = GetProjectRoot();
	const FString CodexArgs = FindUnsupportedCodexServiceTierConfigPath().IsEmpty()
		? FString::Printf(TEXT("app %s"), *HyperAIStudio::Private::QuotePowerShellSingle(ProjectRoot))
		: FString::Printf(TEXT("-c service_tier=fast app %s"), *HyperAIStudio::Private::QuotePowerShellSingle(ProjectRoot));
	const FString Command = FString::Printf(TEXT("Set-Location -LiteralPath %s; & %s %s"),
		*HyperAIStudio::Private::QuotePowerShellSingle(ProjectRoot),
		*HyperAIStudio::Private::QuotePowerShellSingle(CodexPath),
		*CodexArgs);

	OutPlan.bSuccess = true;
	OutPlan.RouteName = TEXT("Codex Desktop");
	OutPlan.ExecutablePath = HyperAIStudio::Private::ResolvePowerShellPath();
	OutPlan.Arguments = FString::Printf(TEXT("-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -Command %s"),
		*HyperAIStudio::Private::QuoteCommandLineDouble(Command));
	OutPlan.WorkingDirectory = ProjectRoot;
	OutMessage = FText::FromString(TEXT("Codex Desktop launch plan ready."));
	return true;
}

bool FHyperAIStudioService::BuildTerminalLaunchPlanForPrompt(const FHyperAIStudioPromptPackage& Package, FHyperAIStudioTerminalLaunchPlan& OutPlan, FText& OutMessage) const
{
	OutPlan = FHyperAIStudioTerminalLaunchPlan();

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (Settings && !Settings->bAllowTerminalLaunch)
	{
		OutMessage = FText::FromString(TEXT("Terminal launch is disabled in HyperAIStudio settings."));
		return false;
	}

	if (Package.PromptPath.IsEmpty() || !FPaths::FileExists(Package.PromptPath))
	{
		OutMessage = FText::FromString(TEXT("Copy or send a prompt before opening an external agent."));
		return false;
	}

	const FString ProjectRoot = GetProjectRoot();
	const FString SendScript = FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("Send-HyperAIStudioPrompt.ps1"));
	if (!FPaths::FileExists(SendScript))
	{
		FText FilesMessage;
		if (!GenerateProjectFiles(FilesMessage) || !FPaths::FileExists(SendScript))
		{
			OutMessage = FText::Format(NSLOCTEXT("HyperAIStudio", "SendScriptMissing", "Send-HyperAIStudioPrompt.ps1 is missing and could not be generated: {0}"), FilesMessage);
			return false;
		}
	}

	const FString ScriptArgs = FString::Printf(TEXT("-NoExit -ExecutionPolicy Bypass -File %s -Agent %s -PromptFile %s"),
		*HyperAIStudio::Private::QuoteCommandLineDouble(SendScript),
		*HyperAIStudio::Private::QuoteCommandLineDouble(Package.AgentName),
		*HyperAIStudio::Private::QuoteCommandLineDouble(Package.PromptPath));

#if PLATFORM_WINDOWS
	FString WindowsTerminalPath;
	if (FindExecutableOnPath(TEXT("wt"), WindowsTerminalPath))
	{
		const FString WtArgs = FString::Printf(TEXT("-d %s powershell %s"),
			*HyperAIStudio::Private::QuoteCommandLineDouble(ProjectRoot),
			*ScriptArgs);
		OutPlan.bSuccess = true;
		OutPlan.bUsesWindowsTerminal = true;
		OutPlan.RouteName = TEXT("Windows Terminal");
		OutPlan.ExecutablePath = WindowsTerminalPath;
		OutPlan.Arguments = WtArgs;
		OutPlan.WorkingDirectory = ProjectRoot;
		OutMessage = FText::FromString(TEXT("External agent launch plan ready."));
		return true;
	}
#endif

	FString PowerShellPath;
	FindExecutableOnPath(TEXT("powershell"), PowerShellPath);
	if (PowerShellPath.IsEmpty())
	{
		PowerShellPath = HyperAIStudio::Private::ResolvePowerShellPath();
	}

	OutPlan.bSuccess = true;
	OutPlan.bUsesPowerShell = true;
	OutPlan.RouteName = TEXT("PowerShell");
	OutPlan.ExecutablePath = PowerShellPath;
	OutPlan.Arguments = ScriptArgs;
	OutPlan.WorkingDirectory = ProjectRoot;
	OutMessage = FText::FromString(TEXT("External agent launch plan ready."));
	return true;
}

bool FHyperAIStudioService::OpenTerminalForPrompt(const FHyperAIStudioPromptPackage& Package, FText& OutMessage) const
{
	auto CopyPromptForManualUse = [this, &Package]()
	{
		const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
		if (Settings && !Settings->bAllowClipboardPromptCopy)
		{
			return false;
		}

		FString PromptToCopy = Package.PromptText;
		if (PromptToCopy.IsEmpty())
		{
			FFileHelper::LoadFileToString(PromptToCopy, *Package.PromptPath);
		}
		if (PromptToCopy.IsEmpty())
		{
			return false;
		}

		CopyTextToClipboard(PromptToCopy);
		return true;
	};

	auto MissingAgentHandled = [&CopyPromptForManualUse, &OutMessage](const FString& DisplayName)
	{
		const bool bCopied = CopyPromptForManualUse();
		OutMessage = FText::FromString(FString::Printf(
			TEXT("%s was not found in PATH or common user install folders. %s After installing it, click Verify; if it still shows Missing, restart Unreal and try again."),
			*DisplayName,
			bCopied ? TEXT("Prompt copied.") : TEXT("Prompt file is ready.")));
		return true;
	};

	if (Package.PromptPath.IsEmpty() || !FPaths::FileExists(Package.PromptPath))
	{
		OutMessage = FText::FromString(TEXT("Copy or send a prompt before opening an external agent."));
		return false;
	}

	const UHyperAIStudioSettings* Settings = GetDefault<UHyperAIStudioSettings>();
	if (Settings && !Settings->bAllowTerminalLaunch)
	{
		const bool bCopied = CopyPromptForManualUse();
		OutMessage = FText::FromString(bCopied
			? TEXT("External agent launch is disabled. Prompt copied; open your agent manually from the project root.")
			: TEXT("External agent launch is disabled. Prompt file is ready; open your agent manually from the project root."));
		return true;
	}

	if (Package.AgentName.Contains(TEXT("Codex"), ESearchCase::IgnoreCase))
	{
		FString CodexPath;
		if (!FindExecutableOnPath(TEXT("codex"), CodexPath))
		{
			return MissingAgentHandled(TEXT("Codex CLI"));
		}

		FHyperAIStudioCodexAppLaunchPlan CodexPlan;
		if (!BuildCodexAppLaunchPlanForPrompt(Package, CodexPlan, OutMessage))
		{
			return false;
		}

		CopyPromptForManualUse();

		uint32 ProcessId = 0;
		const FProcHandle Handle = FPlatformProcess::CreateProc(*CodexPlan.ExecutablePath, *CodexPlan.Arguments, true, true, true, &ProcessId, 0, *CodexPlan.WorkingDirectory, nullptr);
		if (!Handle.IsValid())
		{
			OutMessage = FText::FromString(TEXT("Could not open Codex Desktop for the prompt."));
			return false;
		}

		OutMessage = FText::FromString(TEXT("Prompt copied. Codex Desktop opened for this project. Paste the prompt into Codex if it did not appear automatically."));
		return true;
	}

	auto TryOpenEditorAgent = [this, &Package, &CopyPromptForManualUse, &MissingAgentHandled, &OutMessage](const FString& AgentNeedle, const FString& ExecutableName, const FString& DisplayName)
	{
		if (!Package.AgentName.Contains(AgentNeedle, ESearchCase::IgnoreCase))
		{
			return false;
		}

		FString ExecutablePath;
		if (!FindExecutableOnPath(ExecutableName, ExecutablePath))
		{
			MissingAgentHandled(DisplayName);
			return true;
		}

		CopyPromptForManualUse();
		const FString ProjectRoot = GetProjectRoot();
		const FString Command = FString::Printf(TEXT("Set-Location -LiteralPath %s; & %s ."),
			*HyperAIStudio::Private::QuotePowerShellSingle(ProjectRoot),
			*HyperAIStudio::Private::QuotePowerShellSingle(ExecutablePath));
		const FString Arguments = FString::Printf(TEXT("-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -Command %s"),
			*HyperAIStudio::Private::QuoteCommandLineDouble(Command));

		uint32 ProcessId = 0;
		const FProcHandle Handle = FPlatformProcess::CreateProc(
			*HyperAIStudio::Private::ResolvePowerShellPath(),
			*Arguments,
			true,
			true,
			true,
			&ProcessId,
			0,
			*ProjectRoot,
			nullptr);
		if (!Handle.IsValid())
		{
			OutMessage = FText::FromString(FString::Printf(TEXT("Could not open %s for this project. Prompt copied; paste it into %s from the project root."), *DisplayName, *DisplayName));
			return true;
		}

		OutMessage = FText::FromString(FString::Printf(TEXT("Prompt copied. Opened %s for this project. Paste the prompt into %s if it did not appear automatically."), *DisplayName, *DisplayName));
		return true;
	};

	if (TryOpenEditorAgent(TEXT("Cursor"), TEXT("cursor"), TEXT("Cursor")))
	{
		return true;
	}
	if (Package.AgentName.Contains(TEXT("VS Code"), ESearchCase::IgnoreCase)
		|| Package.AgentName.Contains(TEXT("Copilot"), ESearchCase::IgnoreCase)
		|| Package.AgentName.Contains(TEXT("VSCode"), ESearchCase::IgnoreCase))
	{
		if (TryOpenEditorAgent(TEXT("VS"), TEXT("code"), TEXT("VS Code")))
		{
			return true;
		}
	}

	if (Package.AgentName.Contains(TEXT("Claude"), ESearchCase::IgnoreCase))
	{
		FString ClaudePath;
		if (!FindExecutableOnPath(TEXT("claude"), ClaudePath))
		{
			return MissingAgentHandled(TEXT("Claude Code CLI"));
		}
	}
	else if (Package.AgentName.Contains(TEXT("Gemini"), ESearchCase::IgnoreCase))
	{
		FString GeminiPath;
		if (!FindExecutableOnPath(TEXT("gemini"), GeminiPath))
		{
			return MissingAgentHandled(TEXT("Gemini CLI"));
		}
	}

	FHyperAIStudioTerminalLaunchPlan LaunchPlan;
	if (!BuildTerminalLaunchPlanForPrompt(Package, LaunchPlan, OutMessage))
	{
		return false;
	}

	uint32 ProcessId = 0;
	const FProcHandle Handle = FPlatformProcess::CreateProc(*LaunchPlan.ExecutablePath, *LaunchPlan.Arguments, true, false, false, &ProcessId, 0, *LaunchPlan.WorkingDirectory, nullptr);
	if (!Handle.IsValid())
	{
		OutMessage = FText::FromString(TEXT("Could not open a terminal for the prompt."));
		return false;
	}

	OutMessage = FText::FromString(FString::Printf(TEXT("Opened %s with the HyperAIStudio handoff script. Prompt is copied; paste it into the agent if the terminal does not start it automatically."), *LaunchPlan.RouteName));
	return true;
}

bool FHyperAIStudioService::OpenUnrealTerminal(FText& OutMessage) const
{
	const TSharedPtr<IPlugin> TerminalPlugin = IPluginManager::Get().FindPlugin(TEXT("Terminal"));
	if (!TerminalPlugin.IsValid())
	{
		OutMessage = FText::FromString(TEXT("The Unreal Terminal plugin is not installed in this engine."));
		return false;
	}
	if (!TerminalPlugin->IsEnabled())
	{
		OutMessage = FText::FromString(TEXT("The Unreal Terminal plugin is disabled. Enable Terminal, restart the editor, or use Copy Startup Commands."));
		return false;
	}

	FModuleManager::Get().LoadModule(TEXT("Terminal"));
	const TSharedPtr<SDockTab> TerminalTab = FGlobalTabmanager::Get()->TryInvokeTab(FName(TEXT("Terminal")));
	if (!TerminalTab.IsValid())
	{
		OutMessage = FText::FromString(TEXT("Could not open the Unreal Terminal tab. Enable Terminal and restart the editor."));
		return false;
	}

	OutMessage = FText::FromString(TEXT("Opened Unreal Terminal."));
	return true;
}

void FHyperAIStudioService::CopyTextToClipboard(const FString& Text) const
{
	FPlatformApplicationMisc::ClipboardCopy(*Text);
}

bool FHyperAIStudioService::ConfigureUnrealMCPSettings(FText& OutMessage)
{
	UHyperAIStudioSettings* Settings = GetMutableDefault<UHyperAIStudioSettings>();
	UModelContextProtocolSettings* MCPSettings = GetMutableDefault<UModelContextProtocolSettings>();
	if (!Settings || !MCPSettings)
	{
		OutMessage = FText::FromString(TEXT("Required settings objects are unavailable."));
		return false;
	}

	Settings->UnrealMCPUrlPath = HyperAIStudio::Private::CleanUrlPath(Settings->UnrealMCPUrlPath);
	Settings->bAutoStartUnrealMCP = true;
	Settings->bEnableToolSearch = true;
	Settings->SaveConfig();

	MCPSettings->ServerPortNumber = Settings->UnrealMCPPort;
	MCPSettings->ServerUrlPath = Settings->UnrealMCPUrlPath;
	MCPSettings->bAutoStartServer = Settings->bAutoStartUnrealMCP;
	MCPSettings->bEnableToolSearch = Settings->bEnableToolSearch;
	MCPSettings->SaveConfig();

	OutMessage = FText::FromString(TEXT("Epic Unreal MCP settings configured."));
	return true;
}

bool FHyperAIStudioService::GenerateAgentInstructions(const FString& ProjectRoot, const FString& Endpoint, const UHyperAIStudioSettings* Settings, FText& OutMessage)
{
	const FString AgentsPath = FPaths::Combine(ProjectRoot, TEXT("AGENTS.md"));
	const FString ClaudePath = FPaths::Combine(ProjectRoot, TEXT("CLAUDE.md"));

	FString ExtraServersText;
	TArray<FHyperAIStudioMCPServerEntry> SortedServers = Settings->ExtraServers;
	SortedServers.Sort([](const FHyperAIStudioMCPServerEntry& A, const FHyperAIStudioMCPServerEntry& B)
	{
		return A.Priority < B.Priority;
	});

	for (const FHyperAIStudioMCPServerEntry& Entry : SortedServers)
	{
		if (!Entry.bEnabled)
		{
			continue;
		}
		const FString ServerId = HyperAIStudio::Private::NormalizeServerId(Entry.Id, Entry.DisplayName);
		ExtraServersText += FString::Printf(TEXT("- `%s` priority %d: %s%s"),
			*ServerId,
			Entry.Priority,
			Entry.Transport == EHyperAIStudioMCPTransport::StreamableHttp ? TEXT("HTTP ") : TEXT("command "),
			Entry.Transport == EHyperAIStudioMCPTransport::StreamableHttp ? *Entry.Url : *Entry.Command);
		if (!Entry.Description.IsEmpty())
		{
			ExtraServersText += FString::Printf(TEXT(" - %s"), *Entry.Description);
		}
		if (Entry.Domains.Num() > 0)
		{
			ExtraServersText += FString::Printf(TEXT(" Domains: %s."), *HyperAIStudio::Private::JoinReadable(Entry.Domains, TEXT("")));
		}
		if (Entry.AgentInstructions.Num() > 0)
		{
			ExtraServersText += FString::Printf(TEXT(" Instructions: %s."), *HyperAIStudio::Private::JoinReadable(Entry.AgentInstructions, TEXT("")));
		}
		ExtraServersText += LINE_TERMINATOR;
	}

	if (ExtraServersText.IsEmpty())
	{
		ExtraServersText = TEXT("- No extra MCP servers are enabled yet.") LINE_TERMINATOR;
	}

	const FString Block =
		FString::Printf(TEXT("# HyperAIStudio Agent Instructions%s%s"), LINE_TERMINATOR, LINE_TERMINATOR) +
		TEXT("## Project") LINE_TERMINATOR LINE_TERMINATOR +
		FString::Printf(TEXT("- Root: `%s`%s- Native MCP: `unreal-mcp` at `%s`%s%s"),
			*ProjectRoot, LINE_TERMINATOR, *Endpoint, LINE_TERMINATOR, LINE_TERMINATOR) +
		TEXT("- Use native MCP for Unreal editor questions; do not hand-roll HTTP/PowerShell MCP calls.") LINE_TERMINATOR +
		TEXT("- Connection check: use native MCP only; no PowerShell/HTTP fallback. Say connected and ready, then wait.") LINE_TERMINATOR +
		FString::Printf(TEXT("- If `unreal-mcp` tools are not available, say this agent session is probably not opened with the Unreal project as its working directory. Ask the user to open a new agent session from `%s` so project MCP config loads; this is required for the quick native MCP workflow. Then wait.%s"), *ProjectRoot, LINE_TERMINATOR) +
		TEXT("- Use normal filesystem tools for source files.") LINE_TERMINATOR +
		TEXT("- Do not overlap Unreal MCP calls.") LINE_TERMINATOR LINE_TERMINATOR +
		TEXT("## Fast Paths") LINE_TERMINATOR LINE_TERMINATOR +
		TEXT("- Current level: `call_tool` -> `editor_toolset.toolsets.scene.SceneTools` / `get_current_level` / `{}`.") LINE_TERMINATOR +
		TEXT("- List actors: `call_tool` -> `editor_toolset.toolsets.scene.SceneTools` / `find_actors` / `{\"name\":\"\",\"tag\":\"\",\"collision_channels\":[]}`.") LINE_TERMINATOR LINE_TERMINATOR +
		TEXT("## Reconnect") LINE_TERMINATOR LINE_TERMINATOR +
		TEXT("- If Unreal is closed or disconnected, run `.hyperai/Start-HyperAIStudioEditor.ps1`.") LINE_TERMINATOR +
		TEXT("- Then run `.hyperai/Wait-HyperAIStudioMCP.ps1 -TimeoutSeconds 90` before retrying MCP actions.") LINE_TERMINATOR LINE_TERMINATOR +
		TEXT("## Context Packs") LINE_TERMINATOR LINE_TERMINATOR +
		TEXT("- Only read `.hyperai/context/` files when the prompt explicitly references them.") LINE_TERMINATOR LINE_TERMINATOR +
		TEXT("## Extra MCP Servers") LINE_TERMINATOR LINE_TERMINATOR +
		ExtraServersText +
		LINE_TERMINATOR +
		TEXT("Use extra MCP servers only when relevant to the task.") LINE_TERMINATOR;

	if (!HyperAIStudio::Private::UpsertManagedBlock(AgentsPath, Block, HyperAIStudio::Private::ManagedMarkdownBegin, HyperAIStudio::Private::ManagedMarkdownEnd))
	{
		OutMessage = FText::FromString(TEXT("Could not write AGENTS.md."));
		return false;
	}

	if (Settings->bGenerateClaudeMarkdown && Settings->bEnableClaudeAgent)
	{
		FString Existing;
		FFileHelper::LoadFileToString(Existing, *ClaudePath);
		if (Existing.Contains(HyperAIStudio::Private::ManagedMarkdownBegin))
		{
			const FString OldCrLfImport = TEXT("@AGENTS.md\r\n\r\n");
			const FString OldLfImport = TEXT("@AGENTS.md\n\n");
			if (Existing.StartsWith(OldCrLfImport))
			{
				Existing = Existing.RightChop(OldCrLfImport.Len());
			}
			else if (Existing.StartsWith(OldLfImport))
			{
				Existing = Existing.RightChop(OldLfImport.Len());
			}
		}

		const FString ClaudeBlock =
			FString(TEXT("# Claude Code HyperAIStudio Notes") LINE_TERMINATOR LINE_TERMINATOR) +
			FString::Printf(TEXT("- Project root: `%s`%s- Native MCP: `unreal-mcp` at `%s`%s- Use native MCP for Unreal editor questions; do not hand-roll HTTP/PowerShell MCP calls.%s- Connection check: use native MCP only; no PowerShell/HTTP fallback. Say connected and ready, then wait.%s- If `unreal-mcp` tools are not available, say this agent session is probably not opened with the Unreal project as its working directory. Ask the user to open a new agent session from `%s` so project MCP config loads; this is required for the quick native MCP workflow. Then wait.%s- Fast paths: current level = `SceneTools.get_current_level`; actors = `SceneTools.find_actors` via `call_tool`.%s- If Unreal is disconnected, run `.hyperai/Start-HyperAIStudioEditor.ps1`, then `.hyperai/Wait-HyperAIStudioMCP.ps1 -TimeoutSeconds 90`.%s- Only read `.hyperai/context/` files when the prompt explicitly references them.%s- Do not overlap Unreal MCP calls."),
				*ProjectRoot, LINE_TERMINATOR,
				*Endpoint, LINE_TERMINATOR,
				LINE_TERMINATOR,
				LINE_TERMINATOR,
				*ProjectRoot, LINE_TERMINATOR,
				LINE_TERMINATOR,
				LINE_TERMINATOR,
				LINE_TERMINATOR);
		HyperAIStudio::Private::WriteFileIfChanged(ClaudePath, Existing);
		if (!HyperAIStudio::Private::UpsertManagedBlock(ClaudePath, ClaudeBlock, HyperAIStudio::Private::ManagedMarkdownBegin, HyperAIStudio::Private::ManagedMarkdownEnd))
		{
			OutMessage = FText::FromString(TEXT("Could not write CLAUDE.md."));
			return false;
		}
	}

	OutMessage = FText::FromString(TEXT("Agent instruction files generated."));
	return true;
}

bool FHyperAIStudioService::GenerateClientConfigs(const FString& ProjectRoot, const FString& Endpoint, const UHyperAIStudioSettings* Settings, FText& OutMessage)
{
	TArray<FString> BackupMessages;

	if (Settings->bGenerateCodexConfig && Settings->bEnableCodexAgent)
	{
		const FString TomlBlock = HyperAIStudio::Private::BuildCodexTomlBlock(Endpoint, Settings);
		const FString CodexPath = FPaths::Combine(ProjectRoot, TEXT(".codex"), TEXT("config.toml"));
		if (!HyperAIStudio::Private::UpsertManagedBlock(CodexPath, TomlBlock, HyperAIStudio::Private::ManagedTomlBegin, HyperAIStudio::Private::ManagedTomlEnd))
		{
			OutMessage = FText::FromString(TEXT("Could not write .codex/config.toml."));
			return false;
		}
	}

	if (Settings->bGenerateClaudeConfig && Settings->bEnableClaudeAgent)
	{
		const FString ClaudeMcpPath = FPaths::Combine(ProjectRoot, TEXT(".mcp.json"));
		if (!HyperAIStudio::Private::WriteMcpJsonFile(ClaudeMcpPath, TEXT("mcpServers"), Endpoint, Settings, false, &BackupMessages))
		{
			OutMessage = FText::FromString(TEXT("Could not write .mcp.json."));
			return false;
		}
	}

	if (Settings->bGenerateCursorConfig && Settings->bEnableCursorAgent)
	{
		const FString CursorPath = FPaths::Combine(ProjectRoot, TEXT(".cursor"), TEXT("mcp.json"));
		if (!HyperAIStudio::Private::WriteMcpJsonFile(CursorPath, TEXT("mcpServers"), Endpoint, Settings, false, &BackupMessages))
		{
			OutMessage = FText::FromString(TEXT("Could not write .cursor/mcp.json."));
			return false;
		}
	}

	if (Settings->bGenerateVSCodeConfig && Settings->bEnableVSCodeAgent)
	{
		const FString VSCodePath = FPaths::Combine(ProjectRoot, TEXT(".vscode"), TEXT("mcp.json"));
		if (!HyperAIStudio::Private::WriteMcpJsonFile(VSCodePath, TEXT("servers"), Endpoint, Settings, false, &BackupMessages))
		{
			OutMessage = FText::FromString(TEXT("Could not write .vscode/mcp.json."));
			return false;
		}
	}

	if (Settings->bGenerateGeminiConfig && Settings->bEnableGeminiAgent)
	{
		const FString GeminiPath = FPaths::Combine(ProjectRoot, TEXT(".gemini"), TEXT("settings.json"));
		if (!HyperAIStudio::Private::WriteMcpJsonFile(GeminiPath, TEXT("mcpServers"), Endpoint, Settings, true, &BackupMessages))
		{
			OutMessage = FText::FromString(TEXT("Could not write .gemini/settings.json."));
			return false;
		}
	}

	if (BackupMessages.Num() > 0)
	{
		OutMessage = FText::FromString(FString::Printf(
			TEXT("Agent client configs generated. Backed up existing config before repair: %s"),
			*HyperAIStudio::Private::JoinReadable(BackupMessages, TEXT("none"))));
	}
	else
	{
		OutMessage = FText::FromString(TEXT("Agent client configs generated."));
	}
	return true;
}

bool FHyperAIStudioService::GenerateHelperScripts(const FString& ProjectRoot, const FString& Endpoint, const UHyperAIStudioSettings* Settings, FText& OutMessage)
{
	const FString HyperDir = FPaths::Combine(ProjectRoot, TEXT(".hyperai"));
	IFileManager::Get().MakeDirectory(*HyperDir, true);

	const FString EngineExe = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::EngineDir(), TEXT("Binaries"), TEXT("Win64"), TEXT("UnrealEditor.exe")));
	const FString ProjectFile = FPaths::ConvertRelativePathToFull(FPaths::GetProjectFilePath());
	const FString UrlPath = HyperAIStudio::Private::CleanUrlPath(Settings->UnrealMCPUrlPath);

	FString StartScript;
	StartScript += TEXT("param([switch]$ForceRestart, [int]$TimeoutSeconds = 90)") LINE_TERMINATOR;
	StartScript += TEXT("$ErrorActionPreference = 'Stop'") LINE_TERMINATOR;
	StartScript += FString::Printf(TEXT("$EngineExe = \"%s\"%s"), *EngineExe.Replace(TEXT("\\"), TEXT("\\\\")), LINE_TERMINATOR);
	StartScript += FString::Printf(TEXT("$ProjectFile = \"%s\"%s"), *ProjectFile.Replace(TEXT("\\"), TEXT("\\\\")), LINE_TERMINATOR);
	StartScript += FString::Printf(TEXT("$Port = %u%s"), Settings->UnrealMCPPort, LINE_TERMINATOR);
	StartScript += FString::Printf(TEXT("$UrlPath = \"%s\"%s"), *HyperAIStudio::Private::EscapeJsonString(UrlPath), LINE_TERMINATOR);
	StartScript += TEXT("if (!(Test-Path -LiteralPath $EngineExe)) { throw \"UnrealEditor.exe not found at $EngineExe\" }") LINE_TERMINATOR;
	StartScript += TEXT("if (!(Test-Path -LiteralPath $ProjectFile)) { throw \"Project file not found at $ProjectFile\" }") LINE_TERMINATOR;
	StartScript += TEXT("$escapedProject = $ProjectFile.Replace('\\', '\\\\')") LINE_TERMINATOR;
	StartScript += TEXT("$running = Get-CimInstance Win32_Process -Filter \"Name = 'UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like \"*$ProjectFile*\" }") LINE_TERMINATOR;
	StartScript += TEXT("if ($ForceRestart -and $running) { $running | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; $running = $null }") LINE_TERMINATOR;
	StartScript += TEXT("if (-not $running) {") LINE_TERMINATOR;
	StartScript += TEXT("  $args = @($ProjectFile, '-ModelContextProtocolStartServer', \"-ModelContextProtocolPort=$Port\")") LINE_TERMINATOR;
	StartScript += TEXT("  Start-Process -FilePath $EngineExe -ArgumentList $args -WorkingDirectory (Split-Path -Parent $ProjectFile) | Out-Null") LINE_TERMINATOR;
	StartScript += TEXT("}") LINE_TERMINATOR;
	StartScript += TEXT("& (Join-Path $PSScriptRoot 'Wait-HyperAIStudioMCP.ps1') -Port $Port -UrlPath $UrlPath -TimeoutSeconds $TimeoutSeconds") LINE_TERMINATOR;

	FString WaitScript;
	WaitScript += TEXT("param([int]$Port = 8000, [string]$UrlPath = '/mcp', [int]$TimeoutSeconds = 90)") LINE_TERMINATOR;
	WaitScript += TEXT("$ErrorActionPreference = 'Stop'") LINE_TERMINATOR;
	WaitScript += TEXT("$Endpoint = \"http://127.0.0.1:$Port$UrlPath\"") LINE_TERMINATOR;
	WaitScript += TEXT("$StatusPath = Join-Path $PSScriptRoot 'hyperai-status.json'") LINE_TERMINATOR;
	WaitScript += TEXT("function Write-HyperAIStatus([string]$State, [string]$Message, [int]$ToolCount = 0) {") LINE_TERMINATOR;
	WaitScript += TEXT("  [pscustomobject]@{ generatedAt = (Get-Date).ToString('o'); ready = ($State -eq 'Ready'); state = $State; endpoint = $Endpoint; tools = $ToolCount; message = $Message } | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $StatusPath -Encoding UTF8") LINE_TERMINATOR;
	WaitScript += TEXT("}") LINE_TERMINATOR;
	WaitScript += TEXT("function Convert-McpJson([string]$Content) {") LINE_TERMINATOR;
	WaitScript += TEXT("  $Text = $Content.Trim()") LINE_TERMINATOR;
	WaitScript += TEXT("  if ($Text.StartsWith('event:') -or $Text.StartsWith('data:')) {") LINE_TERMINATOR;
	WaitScript += TEXT("    $DataLines = @()") LINE_TERMINATOR;
	WaitScript += TEXT("    foreach ($Line in ($Text -split \"`r?`n\")) { if ($Line.StartsWith('data:')) { $DataLines += $Line.Substring(5).TrimStart() } }") LINE_TERMINATOR;
	WaitScript += TEXT("    $Text = ($DataLines -join \"`n\")") LINE_TERMINATOR;
	WaitScript += TEXT("  }") LINE_TERMINATOR;
	WaitScript += TEXT("  return $Text | ConvertFrom-Json") LINE_TERMINATOR;
	WaitScript += TEXT("}") LINE_TERMINATOR;
	WaitScript += TEXT("$Deadline = (Get-Date).AddSeconds($TimeoutSeconds)") LINE_TERMINATOR;
	WaitScript += TEXT("$LastError = ''") LINE_TERMINATOR;
	WaitScript += TEXT("while ((Get-Date) -lt $Deadline) {") LINE_TERMINATOR;
	WaitScript += TEXT("  try {") LINE_TERMINATOR;
	WaitScript += TEXT("    $Headers = $null") LINE_TERMINATOR;
	WaitScript += TEXT("    $InitBody = @{ jsonrpc = '2.0'; id = 1; method = 'initialize'; params = @{ protocolVersion = '2025-11-25'; capabilities = @{}; clientInfo = @{ name = 'HyperAIStudio.Wait'; version = '1.0.0' } } } | ConvertTo-Json -Depth 10") LINE_TERMINATOR;
	WaitScript += TEXT("    $Init = Invoke-WebRequest -Uri $Endpoint -Method Post -ContentType 'application/json' -Body $InitBody -UseBasicParsing -TimeoutSec 5") LINE_TERMINATOR;
	WaitScript += TEXT("    $SessionId = $Init.Headers['Mcp-Session-Id']") LINE_TERMINATOR;
	WaitScript += TEXT("    if ($SessionId -is [array]) { $SessionId = $SessionId[0] }") LINE_TERMINATOR;
	WaitScript += TEXT("    if ([string]::IsNullOrWhiteSpace($SessionId)) { throw 'Initialize did not return Mcp-Session-Id.' }") LINE_TERMINATOR;
	WaitScript += TEXT("    $Headers = @{ 'Mcp-Session-Id' = $SessionId }") LINE_TERMINATOR;
	WaitScript += TEXT("    Invoke-WebRequest -Uri $Endpoint -Method Post -ContentType 'application/json' -Headers $Headers -Body '{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}' -UseBasicParsing -TimeoutSec 5 | Out-Null") LINE_TERMINATOR;
		WaitScript += TEXT("    $List = Invoke-WebRequest -Uri $Endpoint -Method Post -ContentType 'application/json' -Headers $Headers -Body '{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\"}' -UseBasicParsing -TimeoutSec 10") LINE_TERMINATOR;
		WaitScript += TEXT("    $Json = Convert-McpJson $List.Content") LINE_TERMINATOR;
		WaitScript += TEXT("    $ToolNames = @($Json.result.tools | ForEach-Object { $_.name })") LINE_TERMINATOR;
		WaitScript += TEXT("    $ToolCount = @($ToolNames).Count") LINE_TERMINATOR;
		WaitScript += TEXT("    try { Invoke-WebRequest -Uri $Endpoint -Method Delete -Headers $Headers -UseBasicParsing -TimeoutSec 5 | Out-Null } catch {}") LINE_TERMINATOR;
		WaitScript += TEXT("    Write-HyperAIStatus 'Ready' \"tools/list reachable with $ToolCount advertised tools.\" $ToolCount") LINE_TERMINATOR;
		WaitScript += TEXT("    exit 0") LINE_TERMINATOR;
	WaitScript += TEXT("  } catch {") LINE_TERMINATOR;
	WaitScript += TEXT("    $LastError = $_.Exception.Message") LINE_TERMINATOR;
	WaitScript += TEXT("    if ($Headers) { try { Invoke-WebRequest -Uri $Endpoint -Method Delete -Headers $Headers -UseBasicParsing -TimeoutSec 5 | Out-Null } catch {} }") LINE_TERMINATOR;
	WaitScript += TEXT("    Write-HyperAIStatus 'Waiting' $LastError 0") LINE_TERMINATOR;
	WaitScript += TEXT("    Start-Sleep -Seconds 2") LINE_TERMINATOR;
	WaitScript += TEXT("  }") LINE_TERMINATOR;
	WaitScript += TEXT("}") LINE_TERMINATOR;
	WaitScript += TEXT("Write-HyperAIStatus 'Timeout' \"Timed out waiting for $Endpoint. Last error: $LastError\" 0") LINE_TERMINATOR;
	WaitScript += TEXT("exit 1") LINE_TERMINATOR;

	FString SendScript;
	SendScript += TEXT("param([string]$Agent = 'Codex', [string]$PromptFile)") LINE_TERMINATOR;
	SendScript += TEXT("$ErrorActionPreference = 'Stop'") LINE_TERMINATOR;
	SendScript += TEXT("$ProjectRoot = Split-Path -Parent $PSScriptRoot") LINE_TERMINATOR;
	SendScript += TEXT("Set-Location -LiteralPath $ProjectRoot") LINE_TERMINATOR;
	SendScript += TEXT("$env:TERM = 'xterm-256color'") LINE_TERMINATOR;
	SendScript += TEXT("function Find-HyperAIStudioCommand {") LINE_TERMINATOR;
	SendScript += TEXT("  param([string]$Name)") LINE_TERMINATOR;
	SendScript += TEXT("  $CandidateNames = @($Name)") LINE_TERMINATOR;
	SendScript += TEXT("  if ([IO.Path]::GetExtension($Name) -eq '') { $CandidateNames = @(\"$Name.exe\", \"$Name.cmd\", \"$Name.bat\", \"$Name.ps1\", $Name) }") LINE_TERMINATOR;
	SendScript += TEXT("  $Dirs = @()") LINE_TERMINATOR;
	SendScript += TEXT("  if (-not [string]::IsNullOrWhiteSpace($env:PATH)) { $Dirs += ($env:PATH -split ';') }") LINE_TERMINATOR;
	SendScript += TEXT("  if (-not [string]::IsNullOrWhiteSpace($env:APPDATA)) { $Dirs += (Join-Path $env:APPDATA 'npm') }") LINE_TERMINATOR;
	SendScript += TEXT("  if (-not [string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path $env:LOCALAPPDATA 'npm')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path $env:LOCALAPPDATA 'Programs\\Microsoft VS Code\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path $env:LOCALAPPDATA 'Programs\\Cursor\\resources\\app\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path $env:LOCALAPPDATA 'Programs\\cursor\\resources\\app\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("  }") LINE_TERMINATOR;
	SendScript += TEXT("  if (-not [string]::IsNullOrWhiteSpace($env:USERPROFILE)) {") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path $env:USERPROFILE '.local\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path $env:USERPROFILE '.claude\\local')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path $env:USERPROFILE '.codex\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("  }") LINE_TERMINATOR;
	SendScript += TEXT("  if (-not [string]::IsNullOrWhiteSpace(${env:ProgramFiles})) {") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path ${env:ProgramFiles} 'Microsoft VS Code\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path ${env:ProgramFiles} 'Cursor\\resources\\app\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path ${env:ProgramFiles} 'nodejs')") LINE_TERMINATOR;
	SendScript += TEXT("  }") LINE_TERMINATOR;
	SendScript += TEXT("  if (-not [string]::IsNullOrWhiteSpace(${env:ProgramFiles(x86)})) {") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path ${env:ProgramFiles(x86)} 'Microsoft VS Code\\bin')") LINE_TERMINATOR;
	SendScript += TEXT("    $Dirs += (Join-Path ${env:ProgramFiles(x86)} 'nodejs')") LINE_TERMINATOR;
	SendScript += TEXT("  }") LINE_TERMINATOR;
	SendScript += TEXT("  foreach ($Dir in ($Dirs | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Select-Object -Unique)) {") LINE_TERMINATOR;
	SendScript += TEXT("    foreach ($CandidateName in $CandidateNames) {") LINE_TERMINATOR;
	SendScript += TEXT("      $Candidate = Join-Path $Dir $CandidateName") LINE_TERMINATOR;
	SendScript += TEXT("      if (Test-Path -LiteralPath $Candidate) { return (Resolve-Path -LiteralPath $Candidate).Path }") LINE_TERMINATOR;
	SendScript += TEXT("    }") LINE_TERMINATOR;
	SendScript += TEXT("  }") LINE_TERMINATOR;
	SendScript += TEXT("  $Command = Get-Command $Name -ErrorAction SilentlyContinue") LINE_TERMINATOR;
	SendScript += TEXT("  if ($Command) { return $Command.Source }") LINE_TERMINATOR;
	SendScript += TEXT("  return $null") LINE_TERMINATOR;
	SendScript += TEXT("}") LINE_TERMINATOR;
	SendScript += TEXT("function Invoke-HyperAIStudioCommand {") LINE_TERMINATOR;
	SendScript += TEXT("  param([string]$CommandPath, [string[]]$CommandArgs = @())") LINE_TERMINATOR;
	SendScript += TEXT("  if ([IO.Path]::GetExtension($CommandPath) -eq '.ps1') { & powershell -NoProfile -ExecutionPolicy Bypass -File $CommandPath @CommandArgs }") LINE_TERMINATOR;
	SendScript += TEXT("  else { & $CommandPath @CommandArgs }") LINE_TERMINATOR;
	SendScript += TEXT("}") LINE_TERMINATOR;
	SendScript += TEXT("if ([string]::IsNullOrWhiteSpace($PromptFile)) { throw 'PromptFile is required.' }") LINE_TERMINATOR;
	SendScript += TEXT("if (!(Test-Path -LiteralPath $PromptFile)) { throw \"Prompt file not found: $PromptFile\" }") LINE_TERMINATOR;
	SendScript += TEXT("$Prompt = Get-Content -Raw -LiteralPath $PromptFile") LINE_TERMINATOR;
	SendScript += TEXT("Set-Clipboard -Value $Prompt") LINE_TERMINATOR;
	SendScript += TEXT("Write-Host 'HyperAIStudio prompt copied to clipboard.' -ForegroundColor Green") LINE_TERMINATOR;
	SendScript += TEXT("Write-Host \"Prompt file: $PromptFile\"") LINE_TERMINATOR;
	SendScript += TEXT("Write-Host 'Opening the selected agent from the project root when it is available. Paste the copied prompt if the app opens without an initial message.'") LINE_TERMINATOR;
	SendScript += TEXT("$AgentKey = $Agent.ToLowerInvariant()") LINE_TERMINATOR;
	SendScript += TEXT("if ($AgentKey -like '*codex*') {") LINE_TERMINATOR;
	SendScript += TEXT("  $CodexCommand = Find-HyperAIStudioCommand 'codex'") LINE_TERMINATOR;
	SendScript += TEXT("  if ($CodexCommand) {") LINE_TERMINATOR;
	SendScript += TEXT("    $CodexArgs = @()") LINE_TERMINATOR;
	SendScript += TEXT("    $CodexConfigCandidates = @()") LINE_TERMINATOR;
	SendScript += TEXT("    $CodexConfigCandidates += (Join-Path $ProjectRoot '.codex\\config.toml')") LINE_TERMINATOR;
	SendScript += TEXT("    if (-not [string]::IsNullOrWhiteSpace($env:CODEX_HOME)) { $CodexConfigCandidates += (Join-Path $env:CODEX_HOME 'config.toml') }") LINE_TERMINATOR;
	SendScript += TEXT("    if (-not [string]::IsNullOrWhiteSpace($env:USERPROFILE)) { $CodexConfigCandidates += (Join-Path $env:USERPROFILE '.codex\\config.toml') }") LINE_TERMINATOR;
	SendScript += TEXT("    if (-not [string]::IsNullOrWhiteSpace($HOME)) { $CodexConfigCandidates += (Join-Path $HOME '.codex\\config.toml') }") LINE_TERMINATOR;
	SendScript += TEXT("    foreach ($CodexConfig in ($CodexConfigCandidates | Select-Object -Unique)) {") LINE_TERMINATOR;
	SendScript += TEXT("      if ((Test-Path -LiteralPath $CodexConfig) -and ((Get-Content -Raw -LiteralPath $CodexConfig) -match \"(?im)^\\s*service_tier\\s*=\\s*['`\"](?!fast['`\"]|flex['`\"])[^'`\"]+['`\"]\")) {") LINE_TERMINATOR;
	SendScript += TEXT("        $CodexArgs += @('-c', 'service_tier=fast')") LINE_TERMINATOR;
	SendScript += TEXT("        Write-Host 'Codex config contains an unsupported service_tier; launching with service_tier=fast override.' -ForegroundColor Yellow") LINE_TERMINATOR;
	SendScript += TEXT("        break") LINE_TERMINATOR;
	SendScript += TEXT("      }") LINE_TERMINATOR;
	SendScript += TEXT("    }") LINE_TERMINATOR;
	SendScript += TEXT("    $CodexArgs += @('app', $ProjectRoot)") LINE_TERMINATOR;
	SendScript += TEXT("    Write-Host \"Opening Codex Desktop from the project root: $CodexCommand\" -ForegroundColor Cyan; Invoke-HyperAIStudioCommand $CodexCommand $CodexArgs") LINE_TERMINATOR;
	SendScript += TEXT("  }") LINE_TERMINATOR;
	SendScript += TEXT("  else { Write-Host 'Codex CLI was not found in PATH or common user install folders.' -ForegroundColor Yellow }") LINE_TERMINATOR;
	SendScript += TEXT("} elseif ($AgentKey -like '*claude*') {") LINE_TERMINATOR;
	SendScript += TEXT("  $ClaudeCommand = Find-HyperAIStudioCommand 'claude'") LINE_TERMINATOR;
	SendScript += TEXT("  if ($ClaudeCommand) { Write-Host \"Opening Claude Code from the project root: $ClaudeCommand\" -ForegroundColor Cyan; Invoke-HyperAIStudioCommand $ClaudeCommand }") LINE_TERMINATOR;
	SendScript += TEXT("  else { Write-Host 'Claude Code CLI was not found in PATH or common user install folders.' -ForegroundColor Yellow }") LINE_TERMINATOR;
	SendScript += TEXT("} elseif ($AgentKey -like '*gemini*') {") LINE_TERMINATOR;
	SendScript += TEXT("  $GeminiCommand = Find-HyperAIStudioCommand 'gemini'") LINE_TERMINATOR;
	SendScript += TEXT("  if ($GeminiCommand) { Write-Host \"Opening Gemini from the project root: $GeminiCommand\" -ForegroundColor Cyan; Invoke-HyperAIStudioCommand $GeminiCommand }") LINE_TERMINATOR;
	SendScript += TEXT("  else { Write-Host 'Gemini CLI was not found in PATH or common user install folders.' -ForegroundColor Yellow }") LINE_TERMINATOR;
	SendScript += TEXT("} elseif ($AgentKey -like '*cursor*') {") LINE_TERMINATOR;
	SendScript += TEXT("  $CursorCommand = Find-HyperAIStudioCommand 'cursor'") LINE_TERMINATOR;
	SendScript += TEXT("  if ($CursorCommand) { Write-Host \"Opening Cursor from the project root: $CursorCommand\" -ForegroundColor Cyan; Invoke-HyperAIStudioCommand $CursorCommand @('.') }") LINE_TERMINATOR;
	SendScript += TEXT("  else { Write-Host 'Cursor CLI was not found in PATH or common user install folders. Open Cursor manually from this project root and paste the copied prompt.' -ForegroundColor Yellow }") LINE_TERMINATOR;
	SendScript += TEXT("} elseif ($AgentKey -like '*vscode*' -or $AgentKey -like '*vs code*' -or $AgentKey -like '*copilot*') {") LINE_TERMINATOR;
	SendScript += TEXT("  $CodeCommand = Find-HyperAIStudioCommand 'code'") LINE_TERMINATOR;
	SendScript += TEXT("  if ($CodeCommand) { Write-Host \"Opening VS Code from the project root: $CodeCommand\" -ForegroundColor Cyan; Invoke-HyperAIStudioCommand $CodeCommand @('.') }") LINE_TERMINATOR;
	SendScript += TEXT("  else { Write-Host 'VS Code CLI was not found in PATH or common user install folders. Open VS Code manually from this project root and paste the copied prompt into Copilot Agent mode.' -ForegroundColor Yellow }") LINE_TERMINATOR;
	SendScript += TEXT("}") LINE_TERMINATOR;

	FString TestCommandsMarkdown;
	TestCommandsMarkdown += TEXT("# HyperAIStudio Test Commands") LINE_TERMINATOR LINE_TERMINATOR;
	TestCommandsMarkdown += TEXT("Run these from the project root or through the HyperAIStudio panel.") LINE_TERMINATOR LINE_TERMINATOR;
	const FHyperAIStudioService Service;
	for (const FHyperAIStudioTestCommand& Command : Service.GetTestCommands())
	{
		TestCommandsMarkdown += FString::Printf(TEXT("## %s%s%s%s%s%s"),
			*Command.Title,
			LINE_TERMINATOR,
			*Command.Description,
			LINE_TERMINATOR,
			LINE_TERMINATOR,
			LINE_TERMINATOR);
		if (!Command.TerminalCommand.IsEmpty())
		{
			TestCommandsMarkdown += TEXT("```powershell") LINE_TERMINATOR;
			TestCommandsMarkdown += Command.TerminalCommand + LINE_TERMINATOR;
			TestCommandsMarkdown += TEXT("```") LINE_TERMINATOR LINE_TERMINATOR;
		}
		TestCommandsMarkdown += TEXT("Prompt intent:") LINE_TERMINATOR LINE_TERMINATOR;
		TestCommandsMarkdown += Command.Intent + LINE_TERMINATOR LINE_TERMINATOR;
	}

	if (!HyperAIStudio::Private::WriteFileIfChanged(FPaths::Combine(HyperDir, TEXT("Start-HyperAIStudioEditor.ps1")), StartScript))
	{
		OutMessage = FText::FromString(TEXT("Could not write Start-HyperAIStudioEditor.ps1."));
		return false;
	}

	if (!HyperAIStudio::Private::WriteFileIfChanged(FPaths::Combine(HyperDir, TEXT("Wait-HyperAIStudioMCP.ps1")), WaitScript))
	{
		OutMessage = FText::FromString(TEXT("Could not write Wait-HyperAIStudioMCP.ps1."));
		return false;
	}

	if (!HyperAIStudio::Private::WriteFileIfChanged(FPaths::Combine(HyperDir, TEXT("Send-HyperAIStudioPrompt.ps1")), SendScript))
	{
		OutMessage = FText::FromString(TEXT("Could not write Send-HyperAIStudioPrompt.ps1."));
		return false;
	}

	if (!HyperAIStudio::Private::WriteFileIfChanged(FPaths::Combine(HyperDir, TEXT("HyperAIStudio-TestCommands.md")), TestCommandsMarkdown))
	{
		OutMessage = FText::FromString(TEXT("Could not write HyperAIStudio-TestCommands.md."));
		return false;
	}

	OutMessage = FText::FromString(TEXT("Helper scripts generated."));
	return true;
}

bool FHyperAIStudioService::WriteStatusJson(const FString& ProjectRoot, const FHyperAIStudioStatus& Status)
{
	TSharedRef<FJsonObject> RootObject = MakeShared<FJsonObject>();
	RootObject->SetStringField(TEXT("generatedAt"), FDateTime::UtcNow().ToIso8601());
	RootObject->SetBoolField(TEXT("ready"), Status.IsReady());
	RootObject->SetStringField(TEXT("state"), Status.IsReady() ? TEXT("Ready") : TEXT("Setup needed"));
	RootObject->SetStringField(TEXT("endpoint"), Status.Endpoint);
	RootObject->SetBoolField(TEXT("unrealMcpModuleAvailable"), Status.bUnrealMCPModuleAvailable);
	RootObject->SetBoolField(TEXT("unrealMcpSettingsConfigured"), Status.bUnrealMCPSettingsConfigured);
	RootObject->SetBoolField(TEXT("requiredPluginsReady"), Status.bRequiredPluginsReady);
	RootObject->SetBoolField(TEXT("serverRunning"), Status.bServerRunning);
	RootObject->SetBoolField(TEXT("portListening"), Status.bPortListening);
	RootObject->SetBoolField(TEXT("toolsListReachable"), Status.bToolsListReachable);
	RootObject->SetBoolField(TEXT("agentFilesReady"), Status.bAgentFilesReady);
	RootObject->SetNumberField(TEXT("configuredPort"), Status.ConfiguredPort);
	RootObject->SetNumberField(TEXT("activePort"), Status.ActivePort);
	RootObject->SetNumberField(TEXT("registeredToolCount"), Status.RegisteredToolCount);
	RootObject->SetNumberField(TEXT("probeToolCount"), Status.ProbeToolCount);
	RootObject->SetNumberField(TEXT("configuredAgentCount"), Status.ConfiguredAgentCount);
	RootObject->SetNumberField(TEXT("supportedAgentCount"), Status.SupportedAgentCount);
	RootObject->SetStringField(TEXT("probeMessage"), Status.ProbeMessage);
	return HyperAIStudio::Private::SerializeJsonToFile(FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("hyperai-status.json")), RootObject);
}

bool FHyperAIStudioService::AreAgentFilesReady(const FString& ProjectRoot, const UHyperAIStudioSettings* Settings)
{
	if (!Settings)
	{
		return false;
	}

	TArray<FString> RequiredFiles;
	RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT("AGENTS.md")));
	RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("Start-HyperAIStudioEditor.ps1")));
	RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("Wait-HyperAIStudioMCP.ps1")));
	RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("Send-HyperAIStudioPrompt.ps1")));
	RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".hyperai"), TEXT("HyperAIStudio-TestCommands.md")));

	if (Settings->bGenerateCodexConfig && Settings->bEnableCodexAgent)
	{
		RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".codex"), TEXT("config.toml")));
	}
	if (Settings->bGenerateClaudeConfig && Settings->bEnableClaudeAgent)
	{
		RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".mcp.json")));
	}
	if (Settings->bGenerateClaudeMarkdown && Settings->bEnableClaudeAgent)
	{
		RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT("CLAUDE.md")));
	}
	if (Settings->bGenerateGeminiConfig && Settings->bEnableGeminiAgent)
	{
		RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".gemini"), TEXT("settings.json")));
	}
	if (Settings->bGenerateCursorConfig && Settings->bEnableCursorAgent)
	{
		RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".cursor"), TEXT("mcp.json")));
	}
	if (Settings->bGenerateVSCodeConfig && Settings->bEnableVSCodeAgent)
	{
		RequiredFiles.Add(FPaths::Combine(ProjectRoot, TEXT(".vscode"), TEXT("mcp.json")));
	}

	for (const FString& RequiredFile : RequiredFiles)
	{
		if (!FPaths::FileExists(RequiredFile))
		{
			return false;
		}
	}

	return true;
}

int32 FHyperAIStudioService::CountConfiguredAgents(const FString& ProjectRoot, const UHyperAIStudioSettings* Settings)
{
	if (!Settings)
	{
		return 0;
	}

	int32 Count = 0;
	if (Settings->bEnableCodexAgent
		&& Settings->bGenerateCodexConfig
		&& FPaths::FileExists(FPaths::Combine(ProjectRoot, TEXT(".codex"), TEXT("config.toml")))
		&& IsExecutableOnPath(TEXT("codex")))
	{
		++Count;
	}
	if (Settings->bEnableClaudeAgent
		&& Settings->bGenerateClaudeConfig
		&& FPaths::FileExists(FPaths::Combine(ProjectRoot, TEXT(".mcp.json")))
		&& IsExecutableOnPath(TEXT("claude")))
	{
		++Count;
	}
	if (Settings->bEnableGeminiAgent
		&& Settings->bGenerateGeminiConfig
		&& FPaths::FileExists(FPaths::Combine(ProjectRoot, TEXT(".gemini"), TEXT("settings.json")))
		&& IsExecutableOnPath(TEXT("gemini")))
	{
		++Count;
	}
	if (Settings->bEnableCursorAgent
		&& Settings->bGenerateCursorConfig
		&& FPaths::FileExists(FPaths::Combine(ProjectRoot, TEXT(".cursor"), TEXT("mcp.json")))
		&& IsExecutableOnPath(TEXT("cursor")))
	{
		++Count;
	}
	if (Settings->bEnableVSCodeAgent
		&& Settings->bGenerateVSCodeConfig
		&& FPaths::FileExists(FPaths::Combine(ProjectRoot, TEXT(".vscode"), TEXT("mcp.json")))
		&& IsExecutableOnPath(TEXT("code")))
	{
		++Count;
	}
	return Count;
}

bool FHyperAIStudioService::IsPortListening(uint32 Port)
{
	if (Port == 0)
	{
		return false;
	}

	ISocketSubsystem* SocketSubsystem = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
	if (!SocketSubsystem)
	{
		return false;
	}

	bool bIsValidIp = false;
	TSharedRef<FInternetAddr> Address = SocketSubsystem->CreateInternetAddr();
	Address->SetIp(TEXT("127.0.0.1"), bIsValidIp);
	Address->SetPort(static_cast<int32>(Port));
	if (!bIsValidIp)
	{
		return false;
	}

	FSocket* Socket = SocketSubsystem->CreateSocket(NAME_Stream, TEXT("HyperAIStudioMCPPortCheck"), false);
	if (!Socket)
	{
		return false;
	}

	Socket->SetNonBlocking(false);
	const bool bConnected = Socket->Connect(*Address);
	SocketSubsystem->DestroySocket(Socket);
	return bConnected;
}

void FHyperAIStudioService::DescribeUnrealMCPToolsAsync(TFunction<void(const FString& Details)> OnComplete) const
{
	const FHyperAIStudioStatus CurrentStatus = GetStatusSync();
	const FString Endpoint = CurrentStatus.Endpoint.IsEmpty()
		? GetEndpoint(CurrentStatus.ConfiguredPort > 0 ? CurrentStatus.ConfiguredPort : 8000, CurrentStatus.UrlPath.IsEmpty() ? TEXT("/mcp") : CurrentStatus.UrlPath)
		: CurrentStatus.Endpoint;

	const FString InitializePayload = FString::Printf(
		TEXT("{\"jsonrpc\":\"%s\",\"id\":1,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"%s\",\"capabilities\":{},\"clientInfo\":{\"name\":\"HyperAIStudio Tools Dialog\",\"version\":\"1.0.0\"}}}"),
		UE::ModelContextProtocol::JsonRpcVersion,
		UE::ModelContextProtocol::ProtocolVersion);

	TSharedRef<IHttpRequest> InitRequest = FHttpModule::Get().CreateRequest();
	InitRequest->SetURL(Endpoint);
	InitRequest->SetVerb(TEXT("POST"));
	InitRequest->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	InitRequest->SetHeader(TEXT("Accept"), TEXT("application/json, text/event-stream"));
	InitRequest->SetContentAsString(InitializePayload);
	InitRequest->OnProcessRequestComplete().BindLambda([Endpoint, OnComplete](FHttpRequestPtr, FHttpResponsePtr InitResponse, bool bInitConnected)
	{
		if (!bInitConnected || !InitResponse.IsValid())
		{
			OnComplete(FString::Printf(TEXT("Could not connect to Unreal MCP initialize endpoint: %s"), *Endpoint));
			return;
		}

		const int32 InitCode = InitResponse->GetResponseCode();
		if (InitCode < 200 || InitCode >= 300)
		{
			OnComplete(FString::Printf(TEXT("Initialize returned HTTP %d."), InitCode));
			return;
		}

		const FString SessionId = InitResponse->GetHeader(TEXT("Mcp-Session-Id"));
		if (SessionId.IsEmpty())
		{
			OnComplete(TEXT("Initialize did not return Mcp-Session-Id."));
			return;
		}

		FString ProtocolVersion = HyperAIStudio::Private::ExtractNegotiatedProtocolVersion(InitResponse->GetContentAsString());
		if (ProtocolVersion.IsEmpty())
		{
			ProtocolVersion = UE::ModelContextProtocol::ProtocolVersion;
		}

		TSharedRef<IHttpRequest> InitializedRequest = FHttpModule::Get().CreateRequest();
		InitializedRequest->SetURL(Endpoint);
		InitializedRequest->SetVerb(TEXT("POST"));
		InitializedRequest->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
		InitializedRequest->SetHeader(TEXT("Accept"), TEXT("application/json, text/event-stream"));
		InitializedRequest->SetHeader(TEXT("Mcp-Session-Id"), SessionId);
		InitializedRequest->SetHeader(TEXT("Mcp-Protocol-Version"), ProtocolVersion);
		InitializedRequest->SetContentAsString(TEXT("{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\",\"params\":{}}"));
		InitializedRequest->OnProcessRequestComplete().BindLambda([Endpoint, SessionId, ProtocolVersion, OnComplete](FHttpRequestPtr, FHttpResponsePtr InitializedResponse, bool bInitializedConnected)
		{
			if (!bInitializedConnected || !InitializedResponse.IsValid())
			{
				HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);
				OnComplete(TEXT("Could not send notifications/initialized."));
				return;
			}

			const int32 InitializedCode = InitializedResponse->GetResponseCode();
			if (InitializedCode < 200 || InitializedCode >= 300)
			{
				HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);
				OnComplete(FString::Printf(TEXT("notifications/initialized returned HTTP %d."), InitializedCode));
				return;
			}

			TSharedRef<IHttpRequest> ListRequest = FHttpModule::Get().CreateRequest();
			ListRequest->SetURL(Endpoint);
			ListRequest->SetVerb(TEXT("POST"));
			ListRequest->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
			ListRequest->SetHeader(TEXT("Accept"), TEXT("application/json, text/event-stream"));
			ListRequest->SetHeader(TEXT("Mcp-Session-Id"), SessionId);
			ListRequest->SetHeader(TEXT("Mcp-Protocol-Version"), ProtocolVersion);
			ListRequest->SetContentAsString(TEXT("{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\"}"));
			ListRequest->OnProcessRequestComplete().BindLambda([Endpoint, SessionId, ProtocolVersion, OnComplete](FHttpRequestPtr, FHttpResponsePtr ListResponse, bool bListConnected)
			{
				if (!bListConnected || !ListResponse.IsValid())
				{
					HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);
					OnComplete(TEXT("Could not connect to tools/list."));
					return;
				}

				const int32 ListCode = ListResponse->GetResponseCode();
				if (ListCode < 200 || ListCode >= 300)
				{
					HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);
					OnComplete(FString::Printf(TEXT("tools/list returned HTTP %d."), ListCode));
					return;
				}

					TArray<FString> ToolNames;
					const FString ToolsListDetails = HyperAIStudio::Private::BuildToolsListDetails(ListResponse->GetContentAsString(), ToolNames);
					HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);
					OnComplete(HyperAIStudio::Private::LimitToolDialogText(ToolsListDetails));
				});
				ListRequest->ProcessRequest();
			});
		InitializedRequest->ProcessRequest();
	});
	InitRequest->ProcessRequest();
}

void FHyperAIStudioService::ProbeToolsListAsync(const FString& Endpoint, TFunction<void(bool bReachable, const FString& Message, int32 ToolCount)> OnComplete)
{
	const FString InitializePayload = FString::Printf(
		TEXT("{\"jsonrpc\":\"%s\",\"id\":1,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"%s\",\"capabilities\":{},\"clientInfo\":{\"name\":\"HyperAIStudio\",\"version\":\"1.0.0\"}}}"),
		UE::ModelContextProtocol::JsonRpcVersion,
		UE::ModelContextProtocol::ProtocolVersion);

	TSharedRef<IHttpRequest> InitRequest = FHttpModule::Get().CreateRequest();
	InitRequest->SetURL(Endpoint);
	InitRequest->SetVerb(TEXT("POST"));
	InitRequest->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	InitRequest->SetContentAsString(InitializePayload);
	InitRequest->OnProcessRequestComplete().BindLambda([Endpoint, OnComplete](FHttpRequestPtr, FHttpResponsePtr InitResponse, bool bInitConnected)
	{
		if (!bInitConnected || !InitResponse.IsValid())
		{
			OnComplete(false, TEXT("Could not connect to Unreal MCP initialize endpoint."), 0);
			return;
		}

		const int32 InitCode = InitResponse->GetResponseCode();
		if (InitCode < 200 || InitCode >= 300)
		{
			OnComplete(false, FString::Printf(TEXT("Initialize returned HTTP %d."), InitCode), 0);
			return;
		}

		const FString SessionId = InitResponse->GetHeader(TEXT("Mcp-Session-Id"));
		if (SessionId.IsEmpty())
		{
			OnComplete(false, TEXT("Initialize did not return Mcp-Session-Id."), 0);
			return;
		}

		FString ProtocolVersion = HyperAIStudio::Private::ExtractNegotiatedProtocolVersion(InitResponse->GetContentAsString());
		if (ProtocolVersion.IsEmpty())
		{
			ProtocolVersion = UE::ModelContextProtocol::ProtocolVersion;
		}

		TSharedRef<IHttpRequest> InitializedRequest = FHttpModule::Get().CreateRequest();
		InitializedRequest->SetURL(Endpoint);
		InitializedRequest->SetVerb(TEXT("POST"));
		InitializedRequest->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
		InitializedRequest->SetHeader(TEXT("Mcp-Session-Id"), SessionId);
		InitializedRequest->SetHeader(TEXT("Mcp-Protocol-Version"), ProtocolVersion);
		InitializedRequest->SetContentAsString(TEXT("{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}"));
		InitializedRequest->OnProcessRequestComplete().BindLambda([Endpoint, SessionId, ProtocolVersion, OnComplete](FHttpRequestPtr, FHttpResponsePtr InitializedResponse, bool bInitializedConnected)
		{
			if (!bInitializedConnected || !InitializedResponse.IsValid())
			{
				HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);
				OnComplete(false, TEXT("Could not send notifications/initialized."), 0);
				return;
			}

			const int32 InitializedCode = InitializedResponse->GetResponseCode();
			if (InitializedCode < 200 || InitializedCode >= 300)
			{
				HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);
				OnComplete(false, FString::Printf(TEXT("notifications/initialized returned HTTP %d."), InitializedCode), 0);
				return;
			}

			TSharedRef<IHttpRequest> ListRequest = FHttpModule::Get().CreateRequest();
			ListRequest->SetURL(Endpoint);
			ListRequest->SetVerb(TEXT("POST"));
			ListRequest->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
			ListRequest->SetHeader(TEXT("Mcp-Session-Id"), SessionId);
			ListRequest->SetHeader(TEXT("Mcp-Protocol-Version"), ProtocolVersion);
			ListRequest->SetContentAsString(TEXT("{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\"}"));
			ListRequest->OnProcessRequestComplete().BindLambda([Endpoint, SessionId, OnComplete](FHttpRequestPtr, FHttpResponsePtr ListResponse, bool bListConnected)
			{
				HyperAIStudio::Private::DeleteMcpSession(Endpoint, SessionId);

				if (!bListConnected || !ListResponse.IsValid())
				{
					OnComplete(false, TEXT("Could not connect to tools/list."), 0);
					return;
				}

				const int32 ListCode = ListResponse->GetResponseCode();
				if (ListCode < 200 || ListCode >= 300)
				{
					OnComplete(false, FString::Printf(TEXT("tools/list returned HTTP %d."), ListCode), 0);
					return;
				}

				int32 ToolCount = 0;
				FString Message;
				if (!HyperAIStudio::Private::ParseToolsListResponse(ListResponse->GetContentAsString(), ToolCount, Message))
				{
					OnComplete(false, Message, 0);
					return;
				}

				OnComplete(true, Message, ToolCount);
			});
			ListRequest->ProcessRequest();
		});
		InitializedRequest->ProcessRequest();
	});
	InitRequest->ProcessRequest();
}
