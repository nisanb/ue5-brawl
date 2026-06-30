# Games by Hyper 2026.

"""Pose Search / Motion Matching tools for UE5 MCP."""

import json


def register_pose_search_tools(server, ue5):

    @server.tool()
    async def edit_pose_search_schema(
        name: str,
        path: str = "/Game",
        skeleton: str = "",
        mirror_data_table: str = "",
        add_channels: str = ""
    ) -> str:
        """Create or edit a Pose Search Schema - defines what features to extract from animations.

        A schema defines the skeleton and feature channels used for motion matching queries.
        If created without channels, default Pose + Trajectory channels are added automatically.

        Channel types (provide as JSON array of objects):
        - Pose: Extract bone poses. bones=[{bone, flags:[Position,Velocity,Rotation,Phase], weight}]
        - Trajectory: Future/past trajectory. samples=[{offset (seconds), flags:[Position,Velocity,VelocityDirection,FacingDirection,...], weight}]
        - Velocity: Bone velocity. bone="BoneName"
        - Position: Bone position. bone="BoneName"
        - Heading: Bone heading direction. bone="BoneName", heading_axis="X"|"Y"|"Z"
        - Phase: Phase channel. bone="BoneName"
        - Curve: Animation curve value. curve_name="CurveName"

        Each channel has a type and optional weight (default 1.0).

        Args:
            name: Schema asset name
            path: Content path (default "/Game")
            skeleton: Path to USkeleton or USkeletalMesh asset
            mirror_data_table: Optional path to UMirrorDataTable for mirroring support
            add_channels: JSON array of channel objects, e.g. '[{"type":"Pose","weight":1.0,"bones":[{"bone":"root","flags":["Position"]}]},{"type":"Trajectory","samples":[{"offset":-0.5},{"offset":0.5}]}]'
        """
        params = {"asset_type": "schema", "name": name, "path": path}
        if skeleton:
            params["skeleton"] = skeleton
        if mirror_data_table:
            params["mirror_data_table"] = mirror_data_table
        if add_channels:
            params["add_channels"] = json.loads(add_channels)
        return await ue5.send_formatted("edit_pose_search", params)

    @server.tool()
    async def edit_pose_search_database(
        name: str,
        path: str = "/Game",
        schema: str = "",
        add_animations: str = "",
        remove_animations: str = ""
    ) -> str:
        """Create or edit a Pose Search Database - stores animation data for motion matching.

        A database holds animation assets indexed against a schema for run-time queries.
        After modification, an async index build is triggered automatically.

        Animation entries (provide as JSON array):
        - asset: Path to animation asset (AnimSequence, BlendSpace, AnimComposite, AnimMontage)
        - enabled: true/false (default true)
        - mirror_option: "UnmirroredOnly"|"MirroredOnly"|"UnmirroredAndMirrored" (default UnmirroredOnly)
        - sampling_range: [min, max] in seconds (default full range)

        Args:
            name: Database asset name
            path: Content path (default "/Game")
            schema: Path to PoseSearchSchema asset to assign
            add_animations: JSON array of animation entries, e.g. '[{"asset":"/Game/Anims/Walk","mirror_option":"UnmirroredAndMirrored"}]'
            remove_animations: JSON array of integer indices to remove, e.g. '[0, 2]'
        """
        params = {"asset_type": "database", "name": name, "path": path}
        if schema:
            params["schema"] = schema
        if add_animations:
            params["add_animations"] = json.loads(add_animations)
        if remove_animations:
            params["remove_animations"] = json.loads(remove_animations)
        return await ue5.send_formatted("edit_pose_search", params)

    @server.tool()
    async def edit_pose_search_normalization_set(
        name: str,
        path: str = "/Game",
        add_databases: str = "",
        remove_databases: str = ""
    ) -> str:
        """Create or edit a Pose Search Normalization Set - groups databases for consistent feature scaling.

        A normalization set collects multiple databases so their features are normalized
        together, ensuring consistent motion matching across different animation sets.

        Args:
            name: Normalization set asset name
            path: Content path (default "/Game")
            add_databases: JSON array of database asset paths, e.g. '["/Game/PoseSearch/DB_Locomotion","/Game/PoseSearch/DB_Combat"]'
            remove_databases: JSON array of integer indices to remove, e.g. '[0]'
        """
        params = {"asset_type": "normalization_set", "name": name, "path": path}
        if add_databases:
            params["add_databases"] = json.loads(add_databases)
        if remove_databases:
            params["remove_databases"] = json.loads(remove_databases)
        return await ue5.send_formatted("edit_pose_search", params)
