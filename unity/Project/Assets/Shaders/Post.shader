Shader "BlackRain/Post"
{
    Properties { _MainTex ("Texture", 2D) = "white" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            float _TimeX;
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
            v2f vert(appdata_base v)
            {
                v2f o; o.pos = UnityObjectToClipPos(v.vertex); o.uv = v.texcoord; return o;
            }
            float hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            fixed4 frag(v2f i) : SV_Target
            {
                float2 uv = i.uv;
                float2 d = uv - 0.5;
                float dist = length(d);
                // subtle chromatic aberration at edges
                float ca = dist * dist * 0.012;
                fixed4 col;
                col.r = tex2D(_MainTex, uv + d * ca).r;
                col.g = tex2D(_MainTex, uv).g;
                col.b = tex2D(_MainTex, uv - d * ca).b;
                col.a = 1;
                // warm/cold grade: lift blues in shadows, warm highlights
                float lum = dot(col.rgb, float3(0.299, 0.587, 0.114));
                col.rgb = lerp(col.rgb, col.rgb * float3(0.92, 1.0, 1.12), (1.0 - lum) * 0.55);
                col.rgb = lerp(col.rgb, col.rgb * float3(1.08, 1.0, 0.9), lum * 0.35);
                // contrast + saturation
                col.rgb = (col.rgb - 0.5) * 1.09 + 0.5;
                col.rgb = lerp(float3(lum, lum, lum), col.rgb, 1.16);
                // vignette
                float vig = smoothstep(0.95, 0.42, dist);
                col.rgb *= lerp(0.55, 1.0, vig);
                // film grain
                float g = hash(uv * float2(1920, 1080) + frac(_TimeX) * 371.0) - 0.5;
                col.rgb += g * 0.028;
                return col;
            }
            ENDCG
        }
    }
    FallBack Off
}
