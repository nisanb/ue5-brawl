// Copyright © 2024-2026 Sk8r. All rights reserved.

#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemComponent.h"
#include "BAAttributeSet.h"
#include "BAASC.generated.h"

/**
 * BrawlArena Ability System Component.
 * Inherits from UAbilitySystemComponent with PawnClass = None.
 * Used for character abilities, attributes, and effects.
 */
UCLASS(Blueprintable)
class BRAWLARENA_API UBAASC : public UAbilitySystemComponent
{
    GENERATED_BODY()

public:
    UBAASC(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());

    // Apply damage to target
    void ApplyDamage(AActor* Target, float DamageAmount);

    // Heal self
    void HealSelf(float HealAmount);

    // Add super charge
    void AddSuperCharge(float ChargeAmount);

    // Check if character is dead
    bool IsDead() const;

    // Respawn the character
    void Respawn();

    // Get the AttributeSet
    UBAAttributeSet* GetAttributeSet() const;

    // Get the Pawn
    APawn* GetOwnerPawn() const;

    // Get the PlayerState
    APlayerState* GetOwnerPlayerState() const;

    // Get the PlayerController
    APlayerController* GetOwnerPlayerController() const;

    // Get the PlayerCameraManager
    APlayerCameraManager* GetOwnerPlayerCameraManager() const;

protected:
    // Respawn timer
    FTimerHandle RespawnTimerHandle;

    // Respawn location
    FVector RespawnLocation;

    // Respawn rotation
    FRotator RespawnRotation;

    bool bHasRespawnTransform = false;

    // Initialize respawn data
    void InitializeRespawnData();

    // Respawn the character after delay
    void DelayedRespawn(float Delay);

    // Perform the actual respawn
    void PerformRespawn();
};
