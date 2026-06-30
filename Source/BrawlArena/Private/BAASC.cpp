// Copyright © 2024-2026 Sk8r. All rights reserved.

#include "BAASC.h"
#include "BAAttributeSet.h"
#include "BACharacter.h"
#include "BAGameMode.h"

#include "AbilitySystemBlueprintLibrary.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"

UBAASC::UBAASC(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer)
{
}

void UBAASC::ApplyDamage(AActor* Target, float DamageAmount)
{
    if (Target == nullptr)
    {
        return;
    }

    UAbilitySystemComponent* TargetASC = UAbilitySystemBlueprintLibrary::GetAbilitySystemComponent(Target);
    UBAAttributeSet* TargetAttributeSet = TargetASC ? const_cast<UBAAttributeSet*>(TargetASC->GetSet<UBAAttributeSet>()) : nullptr;
    if (TargetAttributeSet != nullptr)
    {
        TargetAttributeSet->ApplyDamage(DamageAmount);
        if (UBAASC* TargetBAASC = Cast<UBAASC>(TargetASC))
        {
            if (TargetBAASC->IsDead()
                && TargetBAASC->GetWorld()
                && !TargetBAASC->GetWorld()->GetTimerManager().IsTimerActive(TargetBAASC->RespawnTimerHandle))
            {
                TargetBAASC->DelayedRespawn(3.0f);
            }
        }
    }
}

void UBAASC::HealSelf(float HealAmount)
{
    UBAAttributeSet* AttributeSet = GetAttributeSet();
    if (AttributeSet != nullptr)
    {
        AttributeSet->Heal(HealAmount);
    }
}

void UBAASC::AddSuperCharge(float ChargeAmount)
{
    UBAAttributeSet* AttributeSet = GetAttributeSet();
    if (AttributeSet != nullptr)
    {
        AttributeSet->AddSuperCharge(ChargeAmount);
    }
}

bool UBAASC::IsDead() const
{
    UBAAttributeSet* AttributeSet = GetAttributeSet();
    if (AttributeSet != nullptr)
    {
        return AttributeSet->GetHealth() <= 0.0f;
    }
    return false;
}

void UBAASC::Respawn()
{
    APawn* OwnerPawn = GetOwnerPawn();
    if (OwnerPawn != nullptr)
    {
        if (!bHasRespawnTransform)
        {
            InitializeRespawnData();
        }

        ABACharacter* Character = Cast<ABACharacter>(OwnerPawn);
        if (Character != nullptr)
        {
            if (UBAAttributeSet* AttributeSet = GetAttributeSet())
            {
                AttributeSet->SetHealth(AttributeSet->GetMaxHealth());
            }

            Character->SetActorLocation(RespawnLocation);
            Character->SetActorRotation(RespawnRotation);
            Character->Reset();
        }
    }
}

UBAAttributeSet* UBAASC::GetAttributeSet() const
{
    return const_cast<UBAAttributeSet*>(GetSet<UBAAttributeSet>());
}

APawn* UBAASC::GetOwnerPawn() const
{
    if (APawn* PawnOwner = Cast<APawn>(GetOwner()))
    {
        return PawnOwner;
    }

    if (const APlayerState* PlayerState = Cast<APlayerState>(GetOwner()))
    {
        return PlayerState->GetPawn();
    }

    return nullptr;
}

APlayerState* UBAASC::GetOwnerPlayerState() const
{
    if (APlayerState* PlayerStateOwner = Cast<APlayerState>(GetOwner()))
    {
        return PlayerStateOwner;
    }

    if (const APawn* Pawn = GetOwnerPawn())
    {
        return Pawn->GetPlayerState();
    }

    return nullptr;
}

APlayerController* UBAASC::GetOwnerPlayerController() const
{
    if (APlayerController* ControllerOwner = Cast<APlayerController>(GetOwner()))
    {
        return ControllerOwner;
    }

    if (const APawn* Pawn = GetOwnerPawn())
    {
        return Cast<APlayerController>(Pawn->GetController());
    }

    return nullptr;
}

APlayerCameraManager* UBAASC::GetOwnerPlayerCameraManager() const
{
    return Cast<APlayerCameraManager>(GetOwner());
}

void UBAASC::InitializeRespawnData()
{
    if (const APawn* OwnerPawn = GetOwnerPawn())
    {
        RespawnLocation = OwnerPawn->GetActorLocation();
        RespawnRotation = OwnerPawn->GetActorRotation();
        bHasRespawnTransform = true;
    }

    ABAGameMode* GameMode = GetWorld() ? Cast<ABAGameMode>(GetWorld()->GetAuthGameMode()) : nullptr;
    AController* Controller = GetOwnerPlayerController();
    if (GameMode != nullptr)
    {
        if (AActor* StartSpot = GameMode->FindPlayerStart(Controller))
        {
            RespawnLocation = StartSpot->GetActorLocation();
            RespawnRotation = StartSpot->GetActorRotation();
            bHasRespawnTransform = true;
            return;
        }
    }

    TArray<AActor*> PlayerStarts;
    UGameplayStatics::GetAllActorsOfClass(this, APlayerStart::StaticClass(), PlayerStarts);
    if (!PlayerStarts.IsEmpty())
    {
        RespawnLocation = PlayerStarts[0]->GetActorLocation();
        RespawnRotation = PlayerStarts[0]->GetActorRotation();
        bHasRespawnTransform = true;
    }
}

void UBAASC::DelayedRespawn(float Delay)
{
    GetWorld()->GetTimerManager().SetTimer(RespawnTimerHandle, this, &UBAASC::PerformRespawn, Delay, false);
}

void UBAASC::PerformRespawn()
{
    Respawn();
}
