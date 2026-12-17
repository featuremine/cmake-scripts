#[===[
        COPYRIGHT (c) 2019-2023 by Featuremine Corporation.

        This Source Code Form is subject to the terms of the Mozilla Public
        License, v. 2.0. If a copy of the MPL was not distributed with this
        file, You can obtain one at https://mozilla.org/MPL/2.0/.
]===]

macro(fm_config)
    # Project/toolchain language requirements take precedence over our defaults.
    if(NOT DEFINED CMAKE_CXX_STANDARD)
        set(CMAKE_CXX_STANDARD 20)
    endif()

    if (MSVC)
        # Preserve toolchain Debug/Release flags and CMAKE_MSVC_RUNTIME_LIBRARY.
        # In particular, do not force /GL or replace the debug information flags.
        string(APPEND CMAKE_C_FLAGS " /Zc:preprocessor /W4 /wd4068 /wd4100 /w14789 /w14138 /w14701 /w14702 /w14505 /w34102 /w14101")
        string(APPEND CMAKE_CXX_FLAGS " /Zc:preprocessor /W4 /wd4068 /wd4221 /wd4200 /wd4201 /wd4202 /wd4203 /wd4204 /wd4205 /wd4206 /wd4207 /wd4208 /wd4209 /w14789 /w14138 /w14701 /w14702 /w14505 /w34102 /w14101")
        if(NOT DEFINED CMAKE_C_STANDARD)
            set(CMAKE_C_STANDARD 23)
        endif()
    else()
        if(NOT WIN32)
            SET(CMAKE_C_FLAGS_DEBUG "-g -O0")
            SET(CMAKE_CXX_FLAGS_DEBUG "-g -O0")
            SET(CMAKE_C_FLAGS_RELEASE "-O3 -DNDEBUG")
            SET(CMAKE_CXX_FLAGS_RELEASE "-O3 -DNDEBUG")
        endif()

        if (CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
            string(APPEND CMAKE_CXX_FLAGS " -fconcepts -fpermissive")
            if(NOT WIN32)
                string(APPEND CMAKE_EXE_LINKER_FLAGS " -static-libgcc -static-libstdc++")
                string(APPEND CMAKE_SHARED_LINKER_FLAGS " -static-libgcc -static-libstdc++")
            endif()
            # Keep the legacy GNU default for consumers of C_STD_FLAG, but let
            # CMake select the flag when the project specifies a C standard.
            if(NOT DEFINED CMAKE_C_STANDARD AND NOT DEFINED C_STD_FLAG)
                if(CMAKE_C_COMPILER_VERSION VERSION_LESS "14")
                    set(C_STD_FLAG "-std=gnu2x")
                else()
                    set(C_STD_FLAG "-std=gnu23")
                endif()
            endif()
        elseif (CMAKE_CXX_COMPILER_ID STREQUAL "Clang" OR CMAKE_CXX_COMPILER_ID STREQUAL "AppleClang")
            string(APPEND CMAKE_C_FLAGS " -Qunused-arguments -Wpedantic")
            string(APPEND CMAKE_CXX_FLAGS " -Wpedantic -Wno-c++20-designator -Wno-extra-semi -Wno-c99-extensions -Wno-vla-extension -Wno-flexible-array-extensions -Wno-gnu-statement-expression -Wno-gnu-zero-variadic-macro-arguments -Wno-null-dereference")
            if(NOT DEFINED CMAKE_C_STANDARD)
                set(CMAKE_C_STANDARD 23)
            endif()
        endif ()
        string(APPEND CMAKE_C_FLAGS " -Wduplicate-decl-specifier -Waddress -Warray-bounds -Wchar-subscripts -Winit-self -Wreturn-type -Wsequence-point -Wstrict-aliasing -Wunused-function -Wunused-label -Wunused-variable -Winvalid-pch -Wall")
        string(APPEND CMAKE_CXX_FLAGS " -Waddress -Warray-bounds -Wchar-subscripts -Winit-self -Wreturn-type -Wsequence-point -Wstrict-aliasing -Wunused-function -Wunused-label -Wunused-variable -Winvalid-pch -Wnon-virtual-dtor -Wall")
    endif()
    if (UNIX AND NOT APPLE AND NOT MSVC)
        string(APPEND CMAKE_SHARED_LINKER_FLAGS " -Wl,--exclude-libs,ALL")
    endif()

    if(UNIX)
        add_definitions(-D_FILE_OFFSET_BITS=64)
        set(CMAKE_POSITION_INDEPENDENT_CODE ON)
        set(CMAKE_CXX_VISIBILITY_PRESET hidden)
        set(CMAKE_C_VISIBILITY_PRESET hidden)
        set(CMAKE_VISIBILITY_INLINES_HIDDEN ON)
    endif()
endmacro()
