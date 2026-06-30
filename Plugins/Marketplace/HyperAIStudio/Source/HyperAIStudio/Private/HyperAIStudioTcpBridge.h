// Games by Hyper 2026.

#pragma once

#include "Async/Future.h"
#include "CoreMinimal.h"
#include "HAL/ThreadSafeBool.h"

class FSocket;
class FTcpListener;
struct FIPv4Endpoint;

class FHyperAIStudioTcpBridge
{
public:
	FHyperAIStudioTcpBridge();
	~FHyperAIStudioTcpBridge();

	bool Start(int32 PreferredPort = 55557);
	void Stop();
	bool IsListening() const;
	int32 GetPort() const { return Port; }

private:
	bool HandleClientConnected(FSocket* ClientSocket, const FIPv4Endpoint& ClientEndpoint);
	void HandleClient(FSocket* ClientSocket);
	FString ProcessCommand(const FString& JsonCommand) const;
	TSharedPtr<FJsonObject> ExecuteCommandOnGameThread(const FString& Command, const TSharedPtr<FJsonObject>& Params) const;

	static TSharedPtr<FJsonObject> MakeErrorResponse(const FString& Id, const FString& Message);
	static TSharedPtr<FJsonObject> MakeSuccessResponse(const FString& Id, const TSharedPtr<FJsonObject>& Result);
	static TSharedPtr<FJsonObject> BuildHealthCheck();
	static TSharedPtr<FJsonObject> BuildEditorState();
	static TSharedPtr<FJsonObject> BuildLevelInfo();
	static TSharedPtr<FJsonObject> BuildActors(const TSharedPtr<FJsonObject>& Params);
	static TSharedPtr<FJsonObject> BuildSelectedActors();

	mutable FCriticalSection ClientsLock;
	TUniquePtr<FTcpListener> Listener;
	TArray<FSocket*> ClientSockets;
	TArray<TFuture<void>> ClientTasks;
	int32 Port = 0;
	FThreadSafeBool bStopping = false;
};
