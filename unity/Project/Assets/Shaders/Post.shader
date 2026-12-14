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
                float ca = dist * dist * 0.006;
                fixed4 col;
                col.r = tex2D(_MainTex, uv + d * ca).r;
                col.g = tex2D(_MainTex, uv).g;
                col.b = tex2D(_MainTex, uv - d * ca).b;
                col.a = 1;
                // bright daylight grade: clean sky blues, warm sunlight
                float lum = dot(col.rgb, float3(0.299, 0.587, 0.114));
                col.rgb *= 1.06;
                col.rgb = lerp(col.rgb, col.rgb * float3(1.04, 1.0, 0.94), lum * 0.30);
                // contrast + saturation
                col.rgb = (col.rgb - 0.5) * 1.06 + 0.5;
                col.rgb = lerp(float3(lum, lum, lum), col.rgb, 1.22);
                // gentle vignette only
                float vig = smoothstep(1.05, 0.55, dist);
                col.rgb *= lerp(0.82, 1.0, vig);
                return col;
            }
            ENDCG
        }
    }
    FallBack Off
}
