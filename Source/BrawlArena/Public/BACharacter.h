// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemInterface.h"
#include "GameFramework/Character.h"
#include "BACharacter.generated.h"

class UAbilitySystemComponent;
class UCameraComponent;
class USpringArmComponent;
class UInputMappingContext;
class UInputAction;
class USkeletalMesh;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UAnimSequenceBase;
class ABAProjectile;
struct FInputActionValue;

/**
 * ABACharacter — base playable hero pawn.
 *
 * M1: spring-arm / camera, Enhanced Input (Move / Look / Cast), modular KayKit mesh,
 *     placeholder locomotion animation (idle vs walk).
 *
 * M2+: GAS wiring (ASC from PlayerState, abilities, death/respawn) lives in
 *      BP_PyraCharacter Blueprint child — no new C++ required.
 */
UCLASS(Abstract)
class BRAWLARENA_API ABACharacter : public ACharacter, public IAbilitySystemInterface
{
	GENERATED_BODY()

public:
	ABACharacter();

	virtual void PostInitializeComponents() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	UFUNCTION(BlueprintCallable, Category="BA|Ability")
	ABAProjectile* FireEmberBoltForTest();

protected:
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* InputComponent) override;

	// ── Input handlers ────────────────────────────────────────────────────────
	void Move(const FInputActionValue& Value);
	void Look(const FInputActionValue& Value);
	void FirePressed(const FInputActionValue& Value);

	UFUNCTION(Server, Reliable)
	void ServerFireEmberBolt(FVector_NetQuantize SpawnLocation, FVector_NetQuantizeNormal FireDirection);

	UFUNCTION(BlueprintImplementableEvent, Category="BA|Ability")
	void OnEmberBoltFired();

	// ── Camera ────────────────────────────────────────────────────────────────

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="BA|Camera",
		meta=(AllowPrivateAccess="true"))
	TObjectPtr<USpringArmComponent> SpringArm;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="BA|Camera",
		meta=(AllowPrivateAccess="true"))
	TObjectPtr<UCameraComponent> Camera;

	// ── Enhanced Input ────────────────────────────────────────────────────────

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Input")
	TObjectPtr<UInputAction> CastAction;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Input")
	TObjectPtr<UInputAction> FireAction;

	// ── Equipment (KayKit skeleton has dedicated attach bones) ────────────────

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Equipment")
	TObjectPtr<UStaticMesh> WandMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Equipment")
	FName WandSocket = TEXT("1H_Wand");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Equipment")
	TObjectPtr<UStaticMesh> HatMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Equipment")
	FName HatSocket = TEXT("Mage_Hat");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Equipment")
	TObjectPtr<UStaticMesh> CapeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Equipment")
	FName CapeSocket = TEXT("Mage_Cape");

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> WandComponent;

	// ── Animation (placeholder until full AnimBlueprint) ─────────────────────

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Anim")
	TObjectPtr<UAnimSequenceBase> IdleAnim;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Anim")
	TObjectPtr<UAnimSequenceBase> WalkAnim;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Anim")
	TObjectPtr<UAnimSequenceBase> CastAnim;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Ability")
	float CastDuration = 0.7f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Ability")
	TSubclassOf<ABAProjectile> EmberBoltProjectileClass;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Ability")
	float EmberBoltDamage = 25.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Ability")
	float EmberBoltCooldown = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Ability")
	FVector EmberBoltMuzzleOffset = FVector(90.0f, 0.0f, 55.0f);

	// ── Modular mesh ──────────────────────────────────────────────────────────

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="BA|Modular")
	TArray<TObjectPtr<USkeletalMesh>> AdditionalMeshParts;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> ModularPartComponents;

private:
	// ── Locomotion state ──────────────────────────────────────────────────────
	bool bWasMoving = false;
	bool bCasting   = false;
	float LastEmberBoltTime = -1000.0f;
	FTimerHandle CastTimerHandle;
};
