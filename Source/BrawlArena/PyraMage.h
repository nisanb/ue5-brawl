// Copyright 1998-2024 Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "PyraMage.generated.h"

UCLASS()
class BRAWLARENA_API APyraMage : public ACharacter
{
	GENERATED_BODY()

public:
	APyraMage();

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

public:
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

	// Movement
	void MoveForward(float Value);
	void MoveRight(float Value);

	// Abilities
	void PrimaryAttack();   // M1
	void SecondaryAttack(); // M2
	void AbilityE();        // E ability

private:
	// Movement settings
	UPROPERTY(EditAnywhere, Category = "PyraMage|Movement")
	float WalkSpeed;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Movement")
	float RunSpeed;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Movement")
	float JumpForce;

	// Attack settings
	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float PrimaryAttackCooldown;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float SecondaryAttackCooldown;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float AbilityECooldown;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float PrimaryAttackRange;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float SecondaryAttackRange;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float AbilityERange;

	// Attack damage
	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float PrimaryAttackDamage;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float SecondaryAttackDamage;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Attacks")
	float AbilityEDamage;

	// Cooldown timers
	UPROPERTY()
	float PrimaryAttackTimer;

	UPROPERTY()
	float SecondaryAttackTimer;

	UPROPERTY()
	float AbilityETimer;

	// Attack components
	UPROPERTY(VisibleAnywhere, Category = "PyraMage|Components")
	class USphereComponent* PrimaryAttackSphere;

	UPROPERTY(VisibleAnywhere, Category = "PyraMage|Components")
	class USphereComponent* SecondaryAttackSphere;

	UPROPERTY(VisibleAnywhere, Category = "PyraMage|Components")
	class USphereComponent* AbilityESphere;

	// Visual effects
	UPROPERTY(VisibleAnywhere, Category = "PyraMage|Effects")
	class UParticleSystemComponent* PrimaryAttackEffect;

	UPROPERTY(VisibleAnywhere, Category = "PyraMage|Effects")
	class UParticleSystemComponent* SecondaryAttackEffect;

	UPROPERTY(VisibleAnywhere, Category = "PyraMage|Effects")
	class UParticleSystemComponent* AbilityEEffect;

	// Sound effects
	UPROPERTY(EditAnywhere, Category = "PyraMage|Audio")
	class USoundCue* PrimaryAttackSound;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Audio")
	class USoundCue* SecondaryAttackSound;

	UPROPERTY(EditAnywhere, Category = "PyraMage|Audio")
	class USoundCue* AbilityESound;
};
