// Games by Hyper 2026.

#include "HyperAIStudioTcpBridge.h"

#include "Async/Async.h"
#include "Common/TcpListener.h"
#include "Dom/JsonObject.h"
#include "Editor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "HAL/Event.h"
#include "HAL/PlatformProcess.h"
#include "Interfaces/IPv4/IPv4Address.h"
#include "Interfaces/IPv4/IPv4Endpoint.h"
#include "Misc/App.h"
#include "Misc/EngineVersion.h"
#include "Misc/Paths.h"
#include "Selection.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SocketSubsystem.h"
#include "Sockets.h"

namespace
{
	constexpr int32 MaxBridgeLineBytes = 2 * 1024 * 1024;

	FString JsonObjectToString(const TSharedPtr<FJsonObject>& Object)
	{
		FString Output;
		const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
		FJsonSerializer::Serialize(Object.ToSharedRef(), Writer);
		return Output;
	}

	FString JsonValueToString(const TSharedPtr<FJsonValue>& Value)
	{
		FString Output;
		const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
		FJsonSerializer::Serialize(Value, FString(), Writer);
		return Output;
	}

	FString GetRequestId(const TSharedPtr<FJsonObject>& Request)
	{
		if (!Request.IsValid() || !Request->HasField(TEXT("id")))
		{
			return FString();
		}

		const TSharedPtr<FJsonValue> IdValue = Request->TryGetField(TEXT("id"));
		if (!IdValue.IsValid())
		{
			return FString();
		}

		if (IdValue->Type == EJson::String)
		{
			return IdValue->AsString();
		}
		if (IdValue->Type == EJson::Number)
		{
			return FString::FromInt(static_cast<int32>(IdValue->AsNumber()));
		}
		return JsonValueToString(IdValue);
	}

	UWorld* GetEditorWorld()
	{
		return GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	}

	int32 CountWorldActors(UWorld* World)
	{
		if (!World)
		{
			return 0;
		}

		int32 Count = 0;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			++Count;
		}
		return Count;
	}

	TSharedPtr<FJsonObject> ActorToJson(AActor* Actor)
	{
		const TSharedPtr<FJsonObject> Object = MakeShared<FJsonObject>();
		if (!Actor)
		{
			return Object;
		}

		const FVector Location = Actor->GetActorLocation();
		const FRotator Rotation = Actor->GetActorRotation();
		const FVector Scale = Actor->GetActorScale3D();
		Object->SetStringField(TEXT("name"), Actor->GetName());
		Object->SetStringField(TEXT("label"), Actor->GetActorLabel());
		Object->SetStringField(TEXT("class"), Actor->GetClass() ? Actor->GetClass()->GetName() : FString());
		Object->SetStringField(TEXT("path"), Actor->GetPathName());
		Object->SetBoolField(TEXT("hidden"), Actor->IsHiddenEd());

		const TSharedPtr<FJsonObject> Transform = MakeShared<FJsonObject>();
		Transform->SetNumberField(TEXT("location_x"), Location.X);
		Transform->SetNumberField(TEXT("location_y"), Location.Y);
		Transform->SetNumberField(TEXT("location_z"), Location.Z);
		Transform->SetNumberField(TEXT("rotation_pitch"), Rotation.Pitch);
		Transform->SetNumberField(TEXT("rotation_yaw"), Rotation.Yaw);
		Transform->SetNumberField(TEXT("rotation_roll"), Rotation.Roll);
		Transform->SetNumberField(TEXT("scale_x"), Scale.X);
		Transform->SetNumberField(TEXT("scale_y"), Scale.Y);
		Transform->SetNumberField(TEXT("scale_z"), Scale.Z);
		Object->SetObjectField(TEXT("transform"), Transform);
		return Object;
	}
}

FHyperAIStudioTcpBridge::FHyperAIStudioTcpBridge() = default;

FHyperAIStudioTcpBridge::~FHyperAIStudioTcpBridge()
{
	Stop();
}

bool FHyperAIStudioTcpBridge::Start(int32 PreferredPort)
{
	if (IsListening())
	{
		return true;
	}

	bStopping = false;
	const FIPv4Address Loopback(127, 0, 0, 1);
	for (int32 TryPort = PreferredPort; TryPort < PreferredPort + 10; ++TryPort)
	{
		TUniquePtr<FTcpListener> Candidate = MakeUnique<FTcpListener>(FIPv4Endpoint(Loopback, TryPort), FTimespan::FromSeconds(1.0), false);
		if (Candidate->IsActive())
		{
			Port = TryPort;
			Listener = MoveTemp(Candidate);
			Listener->OnConnectionAccepted().BindRaw(this, &FHyperAIStudioTcpBridge::HandleClientConnected);
			UE_LOG(LogTemp, Log, TEXT("[HyperAIStudio] Hyper UE TCP bridge listening on 127.0.0.1:%d"), Port);
			return true;
		}
	}

	UE_LOG(LogTemp, Warning, TEXT("[HyperAIStudio] Hyper UE TCP bridge could not bind ports %d-%d"), PreferredPort, PreferredPort + 9);
	Port = 0;
	return false;
}

void FHyperAIStudioTcpBridge::Stop()
{
	bStopping = true;
	if (Listener)
	{
		Listener.Reset();
	}

	TArray<TFuture<void>> TasksToWait;
	{
		FScopeLock Lock(&ClientsLock);
		for (FSocket* Socket : ClientSockets)
		{
			if (Socket)
			{
				Socket->Close();
			}
		}
		ClientSockets.Empty();
		TasksToWait = MoveTemp(ClientTasks);
	}

	for (TFuture<void>& Task : TasksToWait)
	{
		Task.Wait();
	}
	Port = 0;
}

bool FHyperAIStudioTcpBridge::IsListening() const
{
	return Listener.IsValid() && Listener->IsActive();
}

bool FHyperAIStudioTcpBridge::HandleClientConnected(FSocket* ClientSocket, const FIPv4Endpoint&)
{
	if (!ClientSocket || bStopping)
	{
		return false;
	}

	{
		FScopeLock Lock(&ClientsLock);
		ClientSockets.Add(ClientSocket);
		TFuture<void> ClientTask = Async(EAsyncExecution::Thread, [this, ClientSocket]()
		{
			HandleClient(ClientSocket);
		});
		ClientTasks.Add(MoveTemp(ClientTask));
	}
	return true;
}

void FHyperAIStudioTcpBridge::HandleClient(FSocket* ClientSocket)
{
	TArray<uint8> Buffer;
	Buffer.Reserve(4096);

	while (!bStopping && ClientSocket)
	{
		uint32 PendingSize = 0;
		if (!ClientSocket->HasPendingData(PendingSize))
		{
			FPlatformProcess::Sleep(0.01f);
			continue;
		}

		uint8 Byte = 0;
		int32 BytesRead = 0;
		if (!ClientSocket->Recv(&Byte, 1, BytesRead) || BytesRead <= 0)
		{
			break;
		}

		if (Byte == '\n')
		{
			const FUTF8ToTCHAR Converter(reinterpret_cast<const ANSICHAR*>(Buffer.GetData()), Buffer.Num());
			const FString Command = FString(Converter.Length(), Converter.Get()).TrimStartAndEnd();
			Buffer.Reset();
			if (!Command.IsEmpty())
			{
				const FString Response = ProcessCommand(Command) + TEXT("\n");
				const FTCHARToUTF8 ResponseUtf8(*Response);
				int32 BytesSent = 0;
				ClientSocket->Send(reinterpret_cast<const uint8*>(ResponseUtf8.Get()), ResponseUtf8.Length(), BytesSent);
			}
			continue;
		}

		if (Buffer.Num() < MaxBridgeLineBytes)
		{
			Buffer.Add(Byte);
		}
	}

	{
		FScopeLock Lock(&ClientsLock);
		ClientSockets.Remove(ClientSocket);
	}
	if (ClientSocket)
	{
		ClientSocket->Close();
		ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->DestroySocket(ClientSocket);
	}
}

FString FHyperAIStudioTcpBridge::ProcessCommand(const FString& JsonCommand) const
{
	TSharedPtr<FJsonObject> Request;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonCommand);
	if (!FJsonSerializer::Deserialize(Reader, Request) || !Request.IsValid())
	{
		return JsonObjectToString(MakeErrorResponse(FString(), TEXT("Invalid JSON command.")));
	}

	const FString Id = GetRequestId(Request);
	FString Command;
	if (!Request->TryGetStringField(TEXT("command"), Command) || Command.TrimStartAndEnd().IsEmpty())
	{
		return JsonObjectToString(MakeErrorResponse(Id, TEXT("Missing command.")));
	}

	const TSharedPtr<FJsonObject>* ParamsObject = nullptr;
	TSharedPtr<FJsonObject> Params = MakeShared<FJsonObject>();
	if (Request->TryGetObjectField(TEXT("params"), ParamsObject) && ParamsObject && ParamsObject->IsValid())
	{
		Params = *ParamsObject;
	}

	TSharedPtr<FJsonObject> Result;
	FEvent* DoneEvent = FPlatformProcess::GetSynchEventFromPool(true);
	AsyncTask(ENamedThreads::GameThread, [this, Command, Params, &Result, DoneEvent]()
	{
		Result = ExecuteCommandOnGameThread(Command, Params);
		DoneEvent->Trigger();
	});

	if (!DoneEvent->Wait(10000))
	{
		FPlatformProcess::ReturnSynchEventToPool(DoneEvent);
		return JsonObjectToString(MakeErrorResponse(Id, FString::Printf(TEXT("Timed out executing command: %s"), *Command)));
	}
	FPlatformProcess::ReturnSynchEventToPool(DoneEvent);

	if (!Result.IsValid())
	{
		return JsonObjectToString(MakeErrorResponse(Id, FString::Printf(TEXT("Unsupported Hyper UE bridge command: %s"), *Command)));
	}
	return JsonObjectToString(MakeSuccessResponse(Id, Result));
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::ExecuteCommandOnGameThread(const FString& Command, const TSharedPtr<FJsonObject>& Params) const
{
	if (Command == TEXT("health_check"))
	{
		return BuildHealthCheck();
	}
	if (Command == TEXT("get_editor_state"))
	{
		return BuildEditorState();
	}
	if (Command == TEXT("get_level_info"))
	{
		return BuildLevelInfo();
	}
	if (Command == TEXT("get_actors"))
	{
		return BuildActors(Params);
	}
	if (Command == TEXT("get_selected_actors"))
	{
		return BuildSelectedActors();
	}
	return nullptr;
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::MakeErrorResponse(const FString& Id, const FString& Message)
{
	const TSharedPtr<FJsonObject> Response = MakeShared<FJsonObject>();
	if (!Id.IsEmpty())
	{
		Response->SetStringField(TEXT("id"), Id);
	}
	Response->SetBoolField(TEXT("success"), false);
	Response->SetStringField(TEXT("error"), Message);
	return Response;
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::MakeSuccessResponse(const FString& Id, const TSharedPtr<FJsonObject>& Result)
{
	const TSharedPtr<FJsonObject> Response = MakeShared<FJsonObject>();
	if (!Id.IsEmpty())
	{
		Response->SetStringField(TEXT("id"), Id);
	}
	Response->SetBoolField(TEXT("success"), true);
	Response->SetObjectField(TEXT("result"), Result.IsValid() ? Result : MakeShared<FJsonObject>());
	return Response;
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::BuildHealthCheck()
{
	const TSharedPtr<FJsonObject> Result = BuildEditorState();
	Result->SetStringField(TEXT("bridge"), TEXT("HyperAIStudio Hyper UE read-only TCP bridge"));
	Result->SetBoolField(TEXT("ready"), GetEditorWorld() != nullptr);
	return Result;
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::BuildEditorState()
{
	UWorld* World = GetEditorWorld();
	const TSharedPtr<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetStringField(TEXT("project_name"), FApp::GetProjectName());
	Result->SetStringField(TEXT("project_dir"), FPaths::ProjectDir());
	Result->SetStringField(TEXT("project_file"), FPaths::GetProjectFilePath());
	Result->SetStringField(TEXT("engine_version"), FEngineVersion::Current().ToString());
	Result->SetBoolField(TEXT("has_editor_world"), World != nullptr);
	Result->SetStringField(TEXT("world_name"), World ? World->GetName() : FString());
	Result->SetStringField(TEXT("world_path"), World && World->GetOutermost() ? World->GetOutermost()->GetName() : FString());
	Result->SetNumberField(TEXT("actor_count"), CountWorldActors(World));
	Result->SetNumberField(TEXT("selected_actor_count"), GEditor ? GEditor->GetSelectedActorCount() : 0);
	return Result;
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::BuildLevelInfo()
{
	UWorld* World = GetEditorWorld();
	const TSharedPtr<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetStringField(TEXT("level_name"), World ? World->GetName() : FString());
	Result->SetStringField(TEXT("level_path"), World && World->GetOutermost() ? World->GetOutermost()->GetName() : FString());
	Result->SetStringField(TEXT("project_name"), FApp::GetProjectName());
	Result->SetStringField(TEXT("engine_version"), FEngineVersion::Current().ToString());
	Result->SetNumberField(TEXT("actor_count"), CountWorldActors(World));
	Result->SetBoolField(TEXT("is_playing"), GEditor ? GEditor->PlayWorld != nullptr : false);
	return Result;
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::BuildActors(const TSharedPtr<FJsonObject>& Params)
{
	UWorld* World = GetEditorWorld();
	const int32 Limit = Params.IsValid() && Params->HasTypedField<EJson::Number>(TEXT("limit"))
		? FMath::Clamp(static_cast<int32>(Params->GetNumberField(TEXT("limit"))), 1, 1000)
		: 500;

	TArray<TSharedPtr<FJsonValue>> Actors;
	int32 TotalCount = 0;
	if (World)
	{
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			++TotalCount;
			if (Actors.Num() < Limit)
			{
				Actors.Add(MakeShared<FJsonValueObject>(ActorToJson(*It)));
			}
		}
	}

	const TSharedPtr<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetNumberField(TEXT("count"), TotalCount);
	Result->SetNumberField(TEXT("returned"), Actors.Num());
	Result->SetArrayField(TEXT("actors"), Actors);
	return Result;
}

TSharedPtr<FJsonObject> FHyperAIStudioTcpBridge::BuildSelectedActors()
{
	TArray<TSharedPtr<FJsonValue>> Actors;
	if (GEditor)
	{
		USelection* Selection = GEditor->GetSelectedActors();
		for (FSelectionIterator It(*Selection); It; ++It)
		{
			if (AActor* Actor = Cast<AActor>(*It))
			{
				Actors.Add(MakeShared<FJsonValueObject>(ActorToJson(Actor)));
			}
		}
	}

	const TSharedPtr<FJsonObject> Result = MakeShared<FJsonObject>();
	Result->SetNumberField(TEXT("count"), Actors.Num());
	Result->SetArrayField(TEXT("actors"), Actors);
	return Result;
}
