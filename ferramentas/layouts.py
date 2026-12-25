import os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','app','src','main','res','layout','')
NS='xmlns:android="http://schemas.android.com/apk/res/android"'
def largo(cl):
    s='_claro' if cl else ''
    dias=''
    amostra=[1,1,0,1,2,0,0]
    for i,l in enumerate('STQQSSD'):
        d='w_feito' if amostra[i]==1 else ('w_hoje'+s if amostra[i]==2 else 'w_vazio'+s)
        dias+=f'''
        <LinearLayout
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:layout_weight="1"
            android:gravity="center_horizontal"
            android:orientation="vertical">

            <TextView
                android:id="@+id/l{i}"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:fontFamily="sans-serif-medium"
                android:importantForAccessibility="no"
                android:text="{l}"
                android:textColor="@color/w_txt2{s}"
                android:textSize="11sp" />

            <ImageView
                android:id="@+id/d{i}"
                android:layout_width="30dp"
                android:layout_height="30dp"
                android:layout_marginTop="4dp"
                android:importantForAccessibility="no"
                android:src="@drawable/{d}" />
        </LinearLayout>'''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- gerado por ferramentas/layouts.py (o claro e o escuro saem do mesmo molde) -->
<LinearLayout {NS}
    android:id="@android:id/background"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="@drawable/w_cartao{s}"
    android:clipToOutline="true"
    android:gravity="center_vertical"
    android:orientation="vertical"
    android:paddingStart="16dp"
    android:paddingTop="12dp"
    android:paddingEnd="16dp"
    android:paddingBottom="12dp"
    android:theme="@android:style/Theme.DeviceDefault">

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:gravity="center_vertical"
        android:orientation="horizontal">

        <ImageView
            android:layout_width="18dp"
            android:layout_height="18dp"
            android:importantForAccessibility="no"
            android:src="@drawable/ic_x_laranja" />

        <TextView
            android:id="@+id/resumo"
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:layout_marginStart="8dp"
            android:layout_weight="1"
            android:ellipsize="end"
            android:fontFamily="sans-serif-medium"
            android:maxLines="1"
            android:text="3 de 4 treinos na semana"
            android:textColor="@color/w_txt{s}"
            android:textSize="13sp" />

        <TextView
            android:id="@+id/seq"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginStart="8dp"
            android:fontFamily="sans-serif-medium"
            android:maxLines="1"
            android:text="🔥 5 semanas"
            android:textColor="@color/marca"
            android:textSize="13sp" />
    </LinearLayout>

    <LinearLayout
        android:id="@+id/semana"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="10dp"
        android:baselineAligned="false"
        android:orientation="horizontal">{dias}
    </LinearLayout>

    <LinearLayout
        android:id="@+id/pe"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="12dp"
        android:gravity="center_vertical"
        android:orientation="horizontal">

        <LinearLayout
            android:layout_width="0dp"
            android:layout_height="wrap_content"
            android:layout_weight="1"
            android:orientation="vertical">

            <TextView
                android:id="@+id/prox_rot"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:maxLines="1"
                android:text="@string/w_proximo"
                android:textColor="@color/w_txt2{s}"
                android:textSize="11sp" />

            <TextView
                android:id="@+id/prox_tit"
                android:layout_width="match_parent"
                android:layout_height="wrap_content"
                android:ellipsize="end"
                android:fontFamily="sans-serif-medium"
                android:maxLines="1"
                android:text="Peito e tríceps"
                android:textColor="@color/w_txt{s}"
                android:textSize="15sp" />
        </LinearLayout>

        <TextView
            android:id="@+id/comecar"
            android:layout_width="wrap_content"
            android:layout_height="40dp"
            android:layout_marginStart="10dp"
            android:background="@drawable/w_botao"
            android:fontFamily="sans-serif-medium"
            android:gravity="center"
            android:maxLines="1"
            android:paddingStart="18dp"
            android:paddingEnd="18dp"
            android:text="@string/w_comecar"
            android:textColor="#FFFFFFFF"
            android:textSize="14sp" />
    </LinearLayout>
</LinearLayout>
'''
def pequeno(cl):
    s='_claro' if cl else ''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!-- gerado por ferramentas/layouts.py (o claro e o escuro saem do mesmo molde) -->
<LinearLayout {NS}
    android:id="@android:id/background"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:background="@drawable/w_cartao{s}"
    android:clipToOutline="true"
    android:gravity="center"
    android:orientation="vertical"
    android:padding="10dp"
    android:theme="@android:style/Theme.DeviceDefault">

    <FrameLayout
        android:layout_width="68dp"
        android:layout_height="68dp">

        <ProgressBar
            android:id="@+id/anel"
            style="@android:style/Widget.ProgressBar.Horizontal"
            android:layout_width="match_parent"
            android:layout_height="match_parent"
            android:indeterminate="false"
            android:max="100"
            android:progress="75"
            android:progressDrawable="@drawable/w_anel{s}" />

        <TextView
            android:id="@+id/num"
            android:layout_width="match_parent"
            android:layout_height="match_parent"
            android:fontFamily="sans-serif-black"
            android:gravity="center"
            android:maxLines="1"
            android:text="3/4"
            android:textColor="@color/w_txt{s}"
            android:textSize="18sp" />
    </FrameLayout>

    <TextView
        android:id="@+id/rot"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="5dp"
        android:maxLines="1"
        android:text="treinos na semana"
        android:textColor="@color/w_txt2{s}"
        android:textSize="11sp" />

    <TextView
        android:id="@+id/seq"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="1dp"
        android:fontFamily="sans-serif-medium"
        android:maxLines="1"
        android:text="🔥 5 semanas"
        android:textColor="@color/marca"
        android:textSize="12sp" />
</LinearLayout>
'''
def notif(fechada, antiga=False):
    bot=lambda i,t,ac: f'''
    <TextView
        android:id="@+id/{i}"
        android:layout_width="wrap_content"
        android:layout_height="{'32dp' if antiga else '36dp'}"
        android:layout_marginStart="8dp"
        android:background="@drawable/n_botao"
        android:contentDescription="@string/{ac}"
        android:fontFamily="sans-serif-medium"
        android:gravity="center"
        android:maxLines="1"
        android:minWidth="52dp"
        android:paddingStart="12dp"
        android:paddingEnd="12dp"
        android:text="@string/{t}"
        android:textColor="@color/marca"
        android:textSize="14sp" />'''
    tam=('21sp' if antiga else '26sp') if fechada else '38sp'
    if fechada:
        return f'''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout {NS}
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:gravity="center_vertical"
    android:orientation="horizontal">

    <LinearLayout
        android:layout_width="0dp"
        android:layout_height="wrap_content"
        android:layout_weight="1"
        android:orientation="vertical">

        <Chronometer
            android:id="@+id/relogio"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:fontFamily="sans-serif-medium"
            android:fontFeatureSettings="tnum"
            android:includeFontPadding="false"
            android:maxLines="1"
            android:textColor="@color/marca"
            android:textSize="{tam}" />

        <TextView
            android:id="@+id/tit"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:visibility="gone" />

        <TextView
            android:id="@+id/sub"
            style="@android:style/TextAppearance.Material.Notification"
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:ellipsize="end"
            android:includeFontPadding="false"
            android:maxLines="1"
            android:textAppearance="@android:style/TextAppearance.Material.Notification"
            android:textSize="{'11.5sp' if antiga else '13sp'}" />
    </LinearLayout>
{bot('mais','desc_mais','desc_mais_acess')}
{bot('pular','desc_pular','desc_pular_acess')}
</LinearLayout>
'''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout {NS}
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:orientation="vertical">

    <TextView
        android:id="@+id/tit"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:includeFontPadding="false"
        android:maxLines="1"
        android:textAppearance="@android:style/TextAppearance.Material.Notification.Title" />

    <Chronometer
        android:id="@+id/relogio"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="2dp"
        android:fontFamily="sans-serif-medium"
        android:fontFeatureSettings="tnum"
        android:includeFontPadding="false"
        android:maxLines="1"
        android:textColor="@color/marca"
        android:textSize="{tam}" />

    <TextView
        android:id="@+id/sub"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="2dp"
        android:ellipsize="end"
        android:maxLines="2"
        android:textAppearance="@android:style/TextAppearance.Material.Notification" />
</LinearLayout>
'''
open(R+'widget_semana.xml','w').write(largo(0)); open(R+'widget_semana_claro.xml','w').write(largo(1))
open(R+'widget_pequeno.xml','w').write(pequeno(0)); open(R+'widget_pequeno_claro.xml','w').write(pequeno(1))
open(R+'notif_descanso.xml','w').write(notif(True,True)); V=R.replace('layout','layout-v31'); os.makedirs(V,exist_ok=True); open(V+'notif_descanso.xml','w').write(notif(True)); open(R+'notif_descanso_aberta.xml','w').write(notif(False))
